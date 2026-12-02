"""Prepare CAISO monthly capacity proxies and rank California weather sites."""
import argparse
import csv
from datetime import datetime
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

YEARS = range(2019, 2026)
TECH = {'Onshore Wind Turbine':'wind', 'Offshore Wind Turbine':'wind',
        'Solar Photovoltaic':'solar', 'Solar Thermal without Energy Storage':'solar',
        'Solar Thermal with Energy Storage':'solar'}


def workbook(path, member_pattern, sheet, header, columns):
    with ZipFile(path) as archive:
        names = [name for name in archive.namelist() if member_pattern in name and name.endswith('.xlsx')]
        if len(names) != 1:
            raise ValueError(f'Expected one workbook in {path}, found {names}')
        return pd.read_excel(BytesIO(archive.read(names[0])), sheet_name=sheet, header=header,
                             usecols=lambda col: col in columns, engine='openpyxl')


def period(year, month, default_month):
    return pd.Period(year=int(year), month=int(month) if pd.notna(month) else default_month, freq='M')


def monthly_capacities(inputs):
    rows, prior = [], {}
    for year in range(2018, 2026):
        path = inputs/f'860_{year}.zip'
        plants = workbook(path, '2___Plant', 'Plant', 1, {'Plant Code','Balancing Authority Code'})
        ba = plants.set_index('Plant Code')['Balancing Authority Code'].to_dict()
        cols = {'Plant Code','Generator ID','Technology','Status','Nameplate Capacity (MW)',
                'Operating Year','Operating Month','Retirement Year','Retirement Month',
                'Month Uprate or Derate Completed','Year Uprate or Derate Completed'}
        sheets = workbook(path,'3_1_Generator',['Operable','Retired and Canceled'],1,cols)
        def generator_key(row):
            return int(row['Plant Code']), str(row['Generator ID']).strip().upper()
        operating, retired = {}, {}
        for row in sheets['Operable'].to_dict('records'):
            if row['Technology'] in TECH and row['Status']=='OP' and ba.get(row['Plant Code'])=='CISO':
                key = generator_key(row)
                if key in operating:
                    raise ValueError(f'Duplicate operating generator {key} in {year}')
                operating[key] = row
        for row in sheets['Retired and Canceled'].to_dict('records'):
            if row['Technology'] in TECH and row['Retirement Year']==year and row['Status']=='RE':
                key = generator_key(row)
                if key in prior or ba.get(row['Plant Code'])=='CISO':
                    retired[key] = row
        if year in YEARS:
            monthly = defaultdict(float)
            frozen = defaultdict(float)
            for key, row in operating.items():
                fuel = TECH[row['Technology']]
                capacity = float(row['Nameplate Capacity (MW)'])
                frozen[fuel] += capacity
                online = period(row['Operating Year'],row['Operating Month'],12)
                changed = row.get('Year Uprate or Derate Completed') == year
                effective = period(year,row.get('Month Uprate or Derate Completed'),12) if changed else None
                old = prior.get(key,{}).get('Nameplate Capacity (MW)',capacity)
                for month in pd.period_range(str(year),periods=12,freq='M'):
                    if month >= online:
                        monthly[month,fuel] += old if effective and month < effective else capacity
            for key,row in retired.items():
                # A reported retirement month is treated as the first month out of service.
                if key in operating:
                    raise ValueError(f'Generator is both operating and retired: {key}')
                online = period(row['Operating Year'],row['Operating Month'],12)
                retired_at = period(year,row['Retirement Month'],12)
                for month in pd.period_range(str(year),periods=12,freq='M'):
                    if online <= month < retired_at:
                        monthly[month,TECH[row['Technology']]] += row['Nameplate Capacity (MW)']
            for month in pd.period_range(str(year),periods=12,freq='M'):
                rows.append(dict(month=str(month),wind_mw=monthly[month,'wind'],solar_mw=monthly[month,'solar'],
                    endyear_wind_mw=frozen['wind'],endyear_solar_mw=frozen['solar']))
        prior = operating
    result = pd.DataFrame(rows)
    if len(result)!=84 or not (result.iloc[:,1:]>0).all().all():
        raise ValueError('Incomplete monthly nameplate capacity proxy.')
    return result


def rank_sites(inputs):
    rows, coords = [], {}
    fields = {'Plant Id','Plant Name','Plant State','Reported\nPrime Mover','Reported\nFuel Type Code',
              'Balancing\nAuthority Code','YEAR','Net Generation\n(Megawatthours)'}
    for year in YEARS:
        frame = workbook(inputs/f'923_{year}.zip','Schedules_2','Page 1 Generation and Fuel Data',5,fields)
        selected = frame.loc[frame['Plant State'].eq('CA') & frame['Balancing\nAuthority Code'].eq('CISO')
                             & frame['Plant Id'].ne(99999)]
        for fuel, prime, code in [('wind','WT','WND'),('solar','PV','SUN')]:
            subset = selected.loc[selected['Reported\nPrime Mover'].eq(prime)
                                  & selected['Reported\nFuel Type Code'].eq(code)]
            if subset.empty or not subset.YEAR.eq(year).all():
                raise ValueError(f'Unexpected EIA-923 records in {year} for {fuel}')
            for plant, name, energy in subset[['Plant Id','Plant Name','Net Generation\n(Megawatthours)']].itertuples(index=False,name=None):
                value = pd.to_numeric(energy,errors='coerce')
                if pd.notna(value):
                    rows.append((fuel,int(plant),name,float(value),year))
        plants = workbook(inputs/f'860_{year}.zip','2___Plant','Plant',1,{'Plant Code','Latitude','Longitude'})
        for plant,lat,lon in plants[['Plant Code','Latitude','Longitude']].itertuples(index=False,name=None):
            if pd.notna(lat) and pd.notna(lon):
                coords[int(plant)]=(lat,lon)
    generation = pd.DataFrame(rows,columns=['fuel','plant_id','plant_name','net_mwh','year'])
    ranked = generation.groupby(['fuel','plant_id'],as_index=False).agg(
        plant_name=('plant_name','last'),net_generation_mwh=('net_mwh','sum'),reporting_years=('year','nunique'))
    ranked = ranked.sort_values(['fuel','net_generation_mwh','plant_id'],ascending=[True,False,True]).groupby('fuel').head(5)
    ranked['rank'] = ranked.groupby('fuel').cumcount()+1
    ranked[['latitude','longitude']] = [coords[int(plant)] for plant in ranked.plant_id]
    return ranked


def extract_hourly(inputs):
    """Extract CAISO UTC hour endings and adjusted MW from the bulk balance files."""
    rows = []
    for year in YEARS:
        for half in ('Jan_Jun','Jul_Dec'):
            with (inputs/f'{year}_{half}.csv').open(encoding='utf-8-sig',newline='') as source:
                reader = csv.DictReader(source)
                legacy_wind = 'Net Generation (MW) from Wind (Adjusted)'
                legacy_solar = 'Net Generation (MW) from Solar (Adjusted)'
                wind_names = [legacy_wind] if legacy_wind in reader.fieldnames else [
                    f'Net Generation (MW) from Wind {kind} Integrated Battery Storage (Adjusted)'
                    for kind in ('with','without')]
                solar_names = [legacy_solar] if legacy_solar in reader.fieldnames else [
                    f'Net Generation (MW) from Solar {kind} Integrated Battery Storage (Adjusted)'
                    for kind in ('with','without','witho')]
                def total(row, fields):
                    # Split source columns can be blank. Preserve an all-blank fuel as missing.
                    values = [int(row[field]) for field in fields if row.get(field)]
                    return sum(values) if values else None
                for row in reader:
                    if row['Balancing Authority']!='CISO':
                        continue
                    stamp = datetime.strptime(row['UTC Time at End of Hour'],'%m/%d/%Y %I:%M:%S %p')
                    day = datetime.strptime(row['Data Date'],'%m/%d/%Y').date().isoformat()
                    rows.append(dict(balancing_authority='CISO',utc_interval_end=stamp.isoformat()+'Z',
                        eia_report_date=day,demand_mw_adjusted=total(row,['Demand (MW) (Adjusted)']),
                        wind_mw_adjusted=total(row,wind_names),solar_mw_adjusted=total(row,solar_names)))
    output = pd.DataFrame(rows).sort_values('utc_interval_end')
    if len(output)!=61_368 or output.utc_interval_end.duplicated().any():
        raise ValueError('Unexpected CAISO timestamps in EIA balance files.')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['capacity','sites','hourly'])
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    stages = {'capacity':monthly_capacities,'sites':rank_sites,'hourly':extract_hourly}
    result = stages[args.stage](args.inputs)
    temporary = args.output.with_suffix('.partial')
    result.to_csv(temporary,index=False)
    temporary.replace(args.output)
    print(result.head(12).to_string(index=False))
    print(f'Wrote {len(result):,} rows to {args.output}')


if __name__ == '__main__':
    main()
