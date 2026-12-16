"""Download the SEC Form 13F data sets into data/.

The list of archives is read from the SEC page that publishes them.
Every request declares who is making it in the User-Agent header, as
the SEC fair access policy requires. The contact is read from the
environment variable SEC_USER_AGENT, so that it is never stored in the
repository. Archives already in data/ are skipped, so the script can
be run again after an interruption.
"""

import os
import re
import shutil
import time
import urllib.request
import zipfile
from pathlib import Path

PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
SITE = "https://www.sec.gov"
DATA = Path("data")
TABLES = ("SUBMISSION", "INFOTABLE", "SUMMARYPAGE")


def user_agent():
    """Return the User-Agent for SEC requests: a name and a contact.

    It is read from the environment variable SEC_USER_AGENT. If the
    variable is missing or empty, the function stops with an error.
    """
    value = os.environ.get("SEC_USER_AGENT", "").strip()
    if not value:
        raise ValueError(
            "Set SEC_USER_AGENT to your name and email, for example: "
            'export SEC_USER_AGENT="Name Surname name@example.com"'
        )
    return value


def fetch(url):
    """Download url and return its content as bytes."""
    request = urllib.request.Request(
        url, headers={"User-Agent": user_agent()}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def archive_links(html):
    """Return the full address of every data set archive in html.

    html is the text of the SEC page. Links to the archives end with
    _form13f.zip; each one is kept once, in the order of the page.
    """
    paths = re.findall(r'href="([^"]+_form13f\.zip)"', html)
    links = []
    for path in paths:
        url = SITE + path
        if url not in links:
            links.append(url)
    return links


def download(url, data_dir=DATA):
    """Download one archive and unpack it into its own folder.

    The folder is named after the archive, without .zip. If it already
    exists, nothing is downloaded and the function returns False. The
    archive is unpacked into a temporary .part folder, which gets its
    final name only after the tables used by the project are found in
    it, so a finished folder is always complete. Some archives keep the
    tables in a single inner folder: that folder is used instead.
    Return True when the archive was downloaded.
    """
    name = url.rsplit("/", 1)[1]
    folder = data_dir / name.removesuffix(".zip")
    if folder.exists():
        return False

    part = data_dir / (folder.name + ".part")
    if part.exists():
        shutil.rmtree(part)

    zip_path = data_dir / name
    with open(zip_path, "wb") as f:
        f.write(fetch(url))
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(part)

    # Some archives keep the tables inside a single folder of their own.
    source = part
    contents = list(part.iterdir())
    if len(contents) == 1 and contents[0].is_dir():
        source = contents[0]

    for table in TABLES:
        if not (source / f"{table}.tsv").exists():
            raise ValueError(f"{name} has no {table}.tsv")

    source.rename(folder)
    if source != part:
        part.rmdir()
    zip_path.unlink()
    return True


if __name__ == "__main__":
    html = fetch(PAGE).decode("utf-8")
    links = archive_links(html)
    print(f"{len(links)} archives found")
    for url in links:
        name = url.rsplit("/", 1)[1]
        if download(url):
            print(f"  downloaded {name}")
            time.sleep(1)
        else:
            print(f"  already in data/: {name}")
