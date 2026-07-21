from pathlib import Path

import pytest

from tctools.xml_wrapper import XmlFile


@pytest.mark.parametrize(
    "file,skip_first",
    [
        ("TwinCAT Project1/TwinCAT Project1.tsproj", 0),
        ("TwinCAT Project1/MyPlc/MyPlc.plcproj", 91),
    ],
)
def test_resave(plc_code, file, skip_first):
    """Open an XML file and save it again to test formatting stuff."""
    file: Path = plc_code / Path(file)

    content_before = file.read_text(encoding="utf-8")

    xml_file = XmlFile(file)
    xml_file.write()

    content_after = file.read_text(encoding="utf-8")
    assert content_after[skip_first:] == content_before[skip_first:]
