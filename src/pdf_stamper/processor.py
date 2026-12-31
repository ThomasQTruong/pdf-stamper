"""Handles all PDF processing logic for the PDF Stamper application."""

import math
import pymupdf
from pdf_stamper.stamp import Stamp
from pdf_stamper.utils import parse_page_ranges


class PDFProcessor:
    """Handles the PDF stamping logic, separate from the GUI.

    Args:
        config (dict): A dictionary containing stamping parameters:
            - 'stamp_path' (Path): Path to the stamp image.
            - 'padding' (float): Spacing around the stamp.
            - 'margin_x' (float): Horizontal margin from page edges.
            - 'margin_y' (float): Vertical margin from page edges.
            - 'threshold' (int): Search threshold for finding empty space.
            - 'exclude' (str): String of page ranges to exclude from stamping.
            - 'start_pos' (int): Starting grid position (0-8).
            - 'search_dir' (int): Search direction grid index (0-8).
        output_callback (callable, optional): Function to log messages.
            Expected signature: func(message, tag=None).
        progress_callback (callable, optional): Function to update progress.
            Expected signature: func(percentage_float).
    """

    def __init__(self, data, output_callback=None, progress_callback=None):
        """Initializes the PDFProcessor with configuration and callbacks."""
        self.data = data
        self.output_callback = output_callback
        self.progress_callback = progress_callback
        self.current_progress = 0

    def run(self, input_dir, output_dir, append_value):
        """Orchestrates the stamping process for all files in the input directory.

        Args:
            input_dir (Path): Path to the directory containing PDFs to stamp.
            output_dir (Path): Path to the directory where stamped PDFs will be saved.
            append_value (str): String to append to the output filename.

        Returns:
            tuple: A tuple containing (success_count, warning_count, error_count).
        """
        success_count = 0
        warning_count = 0
        error_count = 0

        # Open the stamp.
        stamp = Stamp(self.data.stamp_path, self.data.padding)
        # Stamp was unable to initialize.
        if stamp.width == 0:
            if self.output_callback:
                self.output_callback(
                    f"[ERROR] '{self.data.stamp_path}' is missing!", "error"
                )
            return (0, 0, 1)

        # For each pdf in the target directory.
        self.current_progress = 0
        progress_total = self.get_progress_total(input_dir)

        for pdf in input_dir.iterdir():
            # Going through the file, add 1 to progress.
            self.current_progress += 1

            # If it is not a file, skip it.
            if not pdf.is_file():
                warning_count += 1
                if self.output_callback:
                    self.output_callback(
                        f"[WARNING] {pdf.name}: skipped, not a valid file.", "warning"
                    )
                continue

            # Grab output directory and create if it doesnt exist.
            output_dir.mkdir(parents=True, exist_ok=True)

            # Customize the output name.
            output_name = pdf.stem + append_value + pdf.suffix
            output_pdf = output_dir / output_name

            # Add the stamp to the pdf.
            success = self.add_stamp(stamp, pdf, output_pdf, progress_total)
            if success == 1:
                # Returned 1, there was an error.
                error_count += 1
            elif success == 2:
                # Returned 2, there was a warning.
                warning_count += 1
            else:
                success_count += 1

        return success_count, warning_count, error_count

    def add_stamp(self, stamp, input_pdf, output_pdf, progress_total):
        """Stamps all pages of a single PDF file.

        Args:
            stamp (Stamp): Stamp object that contains all the stamp data.
            input_pdf (Path): Path to the source PDF file.
            output_pdf (Path): Path where the stamped PDF will be saved.
            progress_total (int): Total steps for progress bar calculation.

        Returns:
            int: 0 if success, 1 if error, 2 if warning.
        """
        # Open the pdf with pymupdf.
        try:
            doc = pymupdf.open(input_pdf)
        except (pymupdf.FileDataError, pymupdf.EmptyFileError):
            if self.output_callback:
                self.output_callback(
                    f"[ERROR] {input_pdf.name}: could not open PDF.", "error"
                )
            return 1

        # Obtain the excluded pages list.
        excluded_pages = parse_page_ranges(self.data.exclude, len(doc))

        for page_num in range(0, len(doc)):
            # Update progress.
            self.current_progress += 1
            if self.progress_callback:
                self.progress_callback(self.current_progress / progress_total)

            # Skip if in exclusion set.
            if page_num in excluded_pages:
                continue
            
            # PDF page indices start at 0.
            page = doc[page_num]
            page.remove_rotation()

            # Obtain page dimensions and top-left values.
            br = page.rect.br

            # Get x-value based on column.
            x0, x1 = self.get_start_coords(
                self.data.start_pos % 3, br.x, self.data.margin_x, stamp.width
            )

            # Get y-value based on row.
            y0, y1 = self.get_start_coords(
                int(self.data.start_pos / 3),
                br.y,
                self.data.margin_y,
                stamp.height,
            )

            # Check margin x/y values.
            if self.is_out_of_bounds(x0, x1, br.x, self.data.margin_x):
                if self.output_callback:
                    self.output_callback(
                        f"[Skipped] Out of Bounds: marginX ({self.data.margin_x})"
                        f" or stamp width ({stamp.width}) is too high for"
                        + f" the page width ({br.x})!",
                        "warning",
                    )
                doc.close()
                return 2
            if self.is_out_of_bounds(y0, y1, br.y, self.data.margin_y):
                if self.output_callback:
                    self.output_callback(
                        f"[Skipped] Out of Bounds: marginY ({self.data.margin_y})"
                        + f" or stamp height ({stamp.height}) is too high for"
                        + f" the page height ({br.y})!",
                        "warning",
                    )
                doc.close()
                return 2

            rect = pymupdf.Rect(x0, y0, x1, y1)
            # Search is enabled.
            if self.data.threshold > 0 and self.data.search_dir != -1:
                if self.data.search_dir == 4:
                    # Search all of the directions.
                    rect = self.search_all(page, rect, br, [stamp.width, stamp.height])
                else:
                    # Search normally.
                    rect = self.search(page, rect, br, [stamp.width, stamp.height])

            # Clean the padding off before stamping for a centered insertion.
            offset = self.data.padding
            rect += (offset, offset, -offset, -offset)
            page.insert_image(rect, filename=stamp.stamp_path, overlay=True)

        doc.save(output_pdf)
        doc.close()
        return 0

    def search(self, page, rect, br, stamp_size):
        """Searches for an empty spot to stamp at the selected direction.

        Args:
            page (pymupdf.Page): The document page to search on.
            rect (pymupdf.Rect): The rectangle where the stamp goes.
            br (pymupdf.Point): The bottom-right point of the page.
            stamp_size (list[float]): A list containing [stamp_width, stamp_height].

        Returns:
            pymupdf.Rect: The rect with the found position, else original rect.
        """
        # Empty spot at the location already.
        if not page.get_text("text", clip=rect).strip():
            return rect

        search_column = self.data.search_dir % 3
        search_row = int(self.data.search_dir / 3)

        # Calculate thresholds based on direction.
        threshold_x = self.get_real_threshold(search_column)
        threshold_y = self.get_real_threshold(search_row)

        # Diagonal search.
        if self.data.search_dir % 2 == 0:
            # Figure out the end point.
            end_x = self.data.margin_x
            end_y = self.data.margin_y
            if search_column == 1:
                # Middle column.
                end_x = rect.x0
            elif search_column == 2:
                # Right column.
                end_x = br.x - self.data.margin_x - stamp_size[0]

            if search_row == 1:
                end_y = rect.y0
            elif search_row == 2:
                # Bottom row.
                end_y = br.y - self.data.margin_y - stamp_size[1]

            # Calculate the hypotenuse.
            distance = math.hypot(end_x - rect.x0, end_y - rect.y0)

            # No distance to move, return original.
            if distance == 0:
                return rect

            # Apply to threshold.
            threshold_x = ((end_x - rect.x0) / distance) * self.data.threshold
            threshold_y = ((end_y - rect.y0) / distance) * self.data.threshold

        # Extract the positions from the word and make a rect with it.
        word_rects = [
            pymupdf.Rect(w[:4]) for w in page.get_text("words") if w[4].strip()
        ]

        # Search for a free slot using the selected direction.
        search_rect = pymupdf.Rect(
            rect.x0 + threshold_x,
            rect.y0 + threshold_y,
            rect.x1 + threshold_x,
            rect.y1 + threshold_y,
        )

        while not self.is_out_of_bounds(
            search_rect.x0, search_rect.x1, br.x, self.data.margin_x
        ) and not self.is_out_of_bounds(
            search_rect.y0, search_rect.y1, br.y, self.data.margin_y
        ):
            collide = next(
                (word for word in word_rects if search_rect.intersects(word)), None
            )

            # No collision! This is a valid spot.
            if not collide:
                return search_rect

            # Calculate new search rect positions.
            (search_rect.x0, search_rect.y0, search_rect.x1, search_rect.y1) = (
                self.calc_rect_pos(
                    search_rect, collide, [threshold_x, threshold_y], stamp_size
                )
            )

        # No spot found, return the original.
        return rect

    def search_all(self, page, rect, br, stamp_size):
        """Searches for an empty spot to stamp for both x and y axis.

        Args:
            page (pymupdf.Page): The document page to search on.
            rect (pymupdf.Rect): The rectangle where the stamp goes.
            br (pymupdf.Point): The bottom-right point of the page.
            stamp_size (list[float]): A list containing [stamp_width, stamp_height].

        Returns:
            pymupdf.Rect: The rect with the found position, else original rect.
        """
        # Empty spot at the location already.
        if not page.get_text("text", clip=rect).strip():
            return rect

        # Start from the top-left corner.
        search_y0 = self.data.margin_y
        search_y1 = search_y0 + stamp_size[1]

        # Extract the positions from the word and make a rect with it.
        word_rects = [
            pymupdf.Rect(w[:4]) for w in page.get_text("words") if w[4].strip()
        ]

        # While search_rect is not out of y-axis boundary.
        while not self.is_out_of_bounds(search_y0, search_y1, br.y, self.data.margin_y):
            search_x0 = self.data.margin_x
            search_x1 = search_x0 + stamp_size[0]

            # While search_rect is not out of x-axis boundary.
            while not self.is_out_of_bounds(
                search_x0, search_x1, br.x, self.data.margin_x
            ):
                # Create the rectangle for the current test spot.
                search_rect = pymupdf.Rect(search_x0, search_y0, search_x1, search_y1)
                collide = next(
                    (word for word in word_rects if search_rect.intersects(word)), None
                )

                # No collision! This is a valid spot.
                if not collide:
                    return search_rect

                # Move right by the threshold
                search_x0 = collide.x1 + self.data.threshold
                search_x1 = search_x0 + stamp_size[0]

            # Move down to the next row by the threshold
            search_y0 += self.data.threshold
            search_y1 += self.data.threshold

        # No spot found, return original.
        return rect

    def is_out_of_bounds(self, pos0, pos1, max_size, margin):
        """Determines whether the box coordinates are outside of the page bound.

        Args:
            pos0 (float): the x0/y0 coordinate of the box.
            pos1 (float): the x1/y1 coordinate of the box.
            max_size (float): the page height/width.
            margin (float): the inner-distance away from the edge.

        Returns:
            bool: True if the rect is out of bounds, False otherwise.
        """
        return pos0 < margin or pos1 > max_size - margin

    def get_progress_total(self, input_dir):
        """Retrives the progress total (file count + pages).

        Args:
            input_dir (Path): The input directory's path.

        Returns:
            int: The progress total.
        """
        # Create a list of files.
        files = list(input_dir.iterdir())

        # Sum up all pages.
        total_pages = 0
        for file in files:
            try:
                # If it is a pdf file.
                if file.is_file() and file.suffix.lower() == ".pdf":
                    # Add to sum.
                    with pymupdf.open(file) as doc:
                        total_pages += len(doc)
            except (pymupdf.FileDataError, pymupdf.EmptyFileError):
                continue  # Skip corrupted PDFs

        return len(files) + total_pages

    def get_start_coords(self, start_area, end_position, margin, stamp_size):
        """
        Calculates the x OR y coords based on the start_area.

        Args:
            start_area (int): The starting area represented on a 3x3 grid.
            end_position (float): The page's end position.
            margin (float): The spacing away from the page edge.
            stamp_size (float): The 1d size of the stamp (height/width).

        Returns:
            tuple (coord0, coord1): The x OR y coords calculated.
        """
        # First area.
        if start_area == 0:
            return (margin, margin + stamp_size)

        # Middle area, center the stamp.
        if start_area == 1:
            p0 = (end_position - stamp_size) / 2
            return (p0, p0 + stamp_size)

        # Last area.
        return (end_position - margin - stamp_size, end_position - margin)

    def get_real_threshold(self, search_dir):
        """
        Applies the direction to the threshold value.

        Args:
            search_dir (int): The direction of search based off a 3x3 grid.

        Returns:
            int: The real threshold value based on the direction selected
                (left = negative, right = positive, middle = 0).
        """
        if search_dir == 0:  # First area.
            return self.data.threshold * -1
        if search_dir == 1:  # Middle area.
            return 0

        # Last area.
        return self.data.threshold

    def calc_rect_pos(self, search_rect, collide, thresholds, stamp_size):
        """
        Calculates the next position for the rect based on the search_dir.

        Args:
            search_rect (pymupdf.Rect): The current search rect.
            collide (pymupdf.Rect): The collided item's rect.
            thresholds (List[int]): A list that contains the x/y thresholds.
            stamp_size (List[float]): A list that contains stamp width/height.

        Returns:
            tuple (x0, y0, x1, y0): The new search position.
        """
        if self.data.search_dir == 1:
            # Searching up.
            return (
                search_rect.x0,
                collide.y0 + thresholds[1] - stamp_size[1],
                search_rect.x1,
                collide.y0 + thresholds[1],
            )
        if self.data.search_dir == 3:
            # Searching left.
            return (
                collide.x0 + thresholds[0] - stamp_size[0],
                search_rect.y0,
                collide.x0 + thresholds[0],
                search_rect.y1,
            )
        if self.data.search_dir == 5:
            # Searching right.
            return (
                collide.x1 + thresholds[0],
                search_rect.y0,
                collide.x1 + thresholds[0] + stamp_size[0],
                search_rect.y1,
            )
        if self.data.search_dir == 7:
            # Searching down.
            return (
                search_rect.x0,
                collide.y1 + thresholds[1],
                search_rect.x1,
                collide.y1 + thresholds[1] + stamp_size[1],
            )

        # Diagonal, search via threshold only.
        return (
            search_rect.x0 + thresholds[0],
            search_rect.y0 + thresholds[1],
            search_rect.x1 + thresholds[0],
            search_rect.y1 + thresholds[1],
        )
