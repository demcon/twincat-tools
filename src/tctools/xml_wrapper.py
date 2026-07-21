from pathlib import Path

from lxml import etree

from .common import Element, ElementTree


class XmlFile:
    """Custom wrapper for XML files and lxml.

    The main goal is to allow us to maintain as much of the original file formatting as
    possible.

    Items that are considered:
      - Preserve the `<?xml ... ?>` header exactly
        lxml tends to drop this entirely, instead we just read the first line from the
        file and place it back after.
    """

    def __init__(self, file: Path):
        self._file = file

        raw_contents = self._file.read_text(encoding="utf-8")
        self._file_contents: list[str] = raw_contents.splitlines()

        self._xml_parser = etree.XMLParser(strip_cdata=False)
        # Keep CDATA, because TwinCAT files rely on it

        self._tree: ElementTree = etree.parse(file, self._xml_parser)
        self._root: Element = self._tree.getroot()

        # Copy the original header
        self._original_header: str | None = self._get_xml_header()
        # Track the final newline presence
        self._final_newline: str | None = "\n" if raw_contents.endswith("\n") else None

        # Check how closing tags look like:
        self._space_before_self_close = False
        for line in self._file_contents:
            if (pos := line.find("/>")) and pos > 0:
                if line[pos - 1] == " ":
                    self._space_before_self_close = True
                break

    def _get_xml_header(self) -> str | None:
        """Get raw XML header as string."""
        with open(self._file) as fh:
            # Look for the XML header, but we cannot guarantee this is at the
            # top, so search until the root tag comes by, after which we might
            # as well give up

            for _ in range(100):  # Avoid browsing entirely through massive files
                line = fh.readline().strip()
                if line.startswith("<?xml") and line.endswith("?>"):
                    return line

                if line.startswith("<" + self._root.tag):
                    break

        return None  # No XML header at all

    def _keep_empty_elements(self, element: Element):
        if element.text is None:
            line = self._file_contents[element.sourceline - 1]
            if not line.rstrip().endswith("/>"):
                # This element was not self-closing to begin with, make sure it will
                # remain not self-closing:
                element.text = ""

        for child in element:
            self._keep_empty_elements(child)

    def write(self):
        """Re-write the XML file."""
        self._keep_empty_elements(self._root)

        tree_txt: str = etree.tostring(
            self._root, method="xml", doctype=self._original_header, encoding="unicode"
        )

        if self._space_before_self_close:
            tree_txt = tree_txt.replace("/>", " />")

        if self._final_newline is not None:
            tree_txt += self._final_newline
        self._file.write_text(tree_txt, encoding="utf-8")
        # Avoid exporting tree as bytes because that will replace Unicode characters by
