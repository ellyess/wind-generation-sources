# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2", "requests>=2.32"]
# ///
"""Ten-minute active power of La Haute Borne turbine R80711, 2014 and 2015, from the copy of
ENGIE's open SCADA data that OpenOA ships as its example plant (examples/data/la_haute_borne.zip,
pinned to OpenOA release v3.3).

The Mendeley Data re-deposit (doi:10.17632/vmyg4yp3s8.2) covers 2013 to January 2018, but since
December 2026 data.mendeley.com answers scripted downloads with a bot check, so this snippet reads
the shorter OpenOA copy instead. The 37 MB archive also holds reanalysis files, so only the SCADA
CSV is read out of it with HTTP range requests. P_avg is the 10-minute mean active power in kW.
Traps handled: Date_time is French local time with an offset that changes with daylight saving
(+01:00, +02:00), so the offset is parsed and converted to UTC rather than dropped. Whether a
stamp opens or closes its 10 minutes is not stated, so stamps are kept as published. Unlike the
Mendeley copy, no rows were removed: missing values stay empty and negative power (the turbine
drawing power while idle) is kept, so the sum is net of the turbine's own consumption. Use only
la-haute-borne-data-2014-2015.csv as observed data; OpenOA's readme does not say how
plant_data.csv was made, and the ERA5 and MERRA-2 files are reanalysis.
"""

import io
import zipfile

import pandas as pd
import requests

URL = ("https://raw.githubusercontent.com/NatLabRockies/OpenOA/v3.3/"
       "examples/data/la_haute_borne.zip")
FILE = "la-haute-borne-data-2014-2015.csv"


class HttpRange(io.RawIOBase):
    """A seekable, read-only view of a remote file, fetched in pieces by HTTP range requests."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        head = requests.head(url, allow_redirects=True, timeout=60)
        head.raise_for_status()
        self.url, self.size = head.url, int(head.headers["Content-Length"])

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = (offset, self.pos + offset, self.size + offset)[whence]
        return self.pos

    def readinto(self, buf):
        end = min(self.pos + len(buf), self.size)
        if end <= self.pos:
            return 0
        r = requests.get(self.url, headers={"Range": f"bytes={self.pos}-{end - 1}"}, timeout=60)
        r.raise_for_status()
        buf[: len(r.content)] = r.content
        self.pos += len(r.content)
        return len(r.content)


archive = zipfile.ZipFile(io.BufferedReader(HttpRange(URL), buffer_size=1 << 20))
with archive.open(FILE) as f:
    rows = pd.read_csv(f, usecols=["Date_time", "Wind_turbine_name", "P_avg"])
rows = rows[rows["Wind_turbine_name"] == "R80711"]  # the file holds all four turbines

df = (
    rows.assign(time_utc=pd.to_datetime(rows["Date_time"], utc=True))  # offset -> UTC
    .rename(columns={"Wind_turbine_name": "unit_id", "P_avg": "power_kw"})
    .set_index("time_utc")
    .sort_index()[["unit_id", "power_kw"]]
)
print(df)
print(f"{len(df)} 10-minutes ({df['power_kw'].isna().sum()} empty, "
      f"{(df['power_kw'] < 0).sum()} negative), {df['power_kw'].sum() / 6 / 1000:.0f} MWh net")
