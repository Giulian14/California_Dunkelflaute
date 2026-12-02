"""Download one audited ERA5 point series per weather location."""
import argparse
from datetime import date
from hashlib import file_digest
import csv
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode

METROS = [('Los Angeles',34.0,-118.25),('San Diego',32.75,-117.25),
          ('San Jose',37.25,-121.75),('Fresno',36.75,-119.75),('Sacramento',38.5,-121.5)]
VARIABLES = {'demand':'temperature_2m','wind':'wind_speed_100m','solar':'shortwave_radiation,terrestrial_radiation'}
START, STOP = '2019-01-01', '2026-01-01'
# A long request counts as multiple API calls. Space groups at <600 weighted calls/minute.
PER_POINT = ((date.fromisoformat(STOP)-date.fromisoformat(START)).days+1)//14+1
PER_MINUTE = 550
attempts = []


def request(point, directory):
    params = dict(latitude=point['latitude'],longitude=point['longitude'],
                  start_date=START,end_date=STOP,hourly=VARIABLES[point['type']],
                  models='era5',wind_speed_unit='ms',timezone='UTC',
                  elevation='nan',cell_selection='nearest')
    url = 'https://archive-api.open-meteo.com/v1/archive?'+urlencode(params)
    file = directory/f"{point['key']}.json"
    if not file.exists():
        current = time.monotonic()
        attempts[:] = [when for when in attempts if current-when<62]
        if len(attempts)*PER_POINT+PER_POINT>PER_MINUTE:
            time.sleep(max(0,62-(current-attempts[0])))
            attempts[:] = [when for when in attempts if time.monotonic()-when<62]
        attempts.append(time.monotonic())
        buffer = file.with_suffix('.partial')
        subprocess.run(['curl','-fsSL','--max-time','75',url,'-o',str(buffer)],check=True)
        parsed = json.loads(buffer.read_text())
        if 'hourly' not in parsed:
            raise ValueError(f"Weather response was incomplete for {point['key']}.")
        buffer.rename(file)
    parsed = json.loads(file.read_text())
    print(point['key'],len(parsed['hourly']['time']),flush=True)
    with file.open('rb') as source:
        checksum = file_digest(source,'sha256').hexdigest()
    return dict(**point, actual_latitude=parsed['latitude'], actual_longitude=parsed['longitude'],
                source_url=url,sha256=checksum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sites',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    directory = args.output/'weather'
    directory.mkdir(parents=True,exist_ok=True)
    points = [dict(type='demand',key=f'metro_{i}',name=name,latitude=lat,longitude=lon)
              for i,(name,lat,lon) in enumerate(METROS,1)]
    with args.sites.open() as f:
        for site in csv.DictReader(f):
            points.append(dict(type=site['fuel'],key=f"{site['fuel']}_{site['plant_id']}",
                name=site['plant_name'],latitude=round(float(site['latitude'])*4)/4,
                longitude=round(float(site['longitude'])*4)/4))
    completed = [request(point,directory) for point in points]
    with (args.output/'weather_sources.csv').open('w') as f:
        writer = csv.DictWriter(f,fieldnames=list(completed[0]))
        writer.writeheader()
        writer.writerows(completed)


if __name__ == '__main__':
    main()
