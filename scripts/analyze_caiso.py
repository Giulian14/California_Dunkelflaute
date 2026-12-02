"""Detect observed low-wind/solar episodes and compare weather and load in CAISO."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

RULES = ['both_below_20pct_gt24h','combined_below_6pct_48h','lowest_5pct_combined_48h']
WEATHER = {'wind':'wind_speed_100m','solar':'shortwave_radiation','demand':'temperature_2m'}
UNITS = {'wind_speed_100m':'m/s','shortwave_radiation':'W/m²',
         'temperature_2m':'°C','terrestrial_radiation':'W/m²'}


def load_grid(path, capacity):
    """Use Pacific report dates for capacity and UTC end labels for sequences."""
    frame = pd.read_csv(path)
    frame = frame.loc[frame.balancing_authority.eq('CISO')].copy()
    frame.index = pd.DatetimeIndex(pd.to_datetime(frame.utc_interval_end,utc=True),name='utc_interval_end')
    expected = pd.date_range('2019-01-01 09:00','2026-01-01 08:00',freq='h',tz='UTC')
    if not frame.index.equals(expected):
        raise ValueError('CAISO record must have complete, consecutive UTC timestamps.')
    starts = (frame.index-pd.Timedelta(hours=1)).tz_convert('America/Los_Angeles')
    if not np.array_equal(starts.strftime('%Y-%m-%d'),frame.eia_report_date):
        raise ValueError('Reporting dates differ from Pacific interval-start dates.')
    frame['year'],frame['month'],frame['hour'] = starts.year,starts.month,starts.hour
    monthly = pd.read_csv(capacity).set_index('month')
    frame = frame.join(monthly,on=starts.strftime('%Y-%m'))
    if frame[['wind_mw','solar_mw']].isna().any().any():
        raise ValueError('Monthly capacity coverage is incomplete.')
    frame['effective_wind_cf'] = frame.wind_mw_adjusted/frame.wind_mw
    frame['effective_solar_cf'] = frame.solar_mw_adjusted/frame.solar_mw
    frame['combined_cf'] = (frame.wind_mw_adjusted+frame.solar_mw_adjusted)/(frame.wind_mw+frame.solar_mw)
    frame['net_load_mw'] = frame.demand_mw_adjusted-frame.wind_mw_adjusted-frame.solar_mw_adjusted
    return frame


def runs(mask):
    """Return positions [start, stop) of continuous True intervals."""
    return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)


def coverage_from_windows(qualifying_endpoints, window_hours):
    """Union hourly intervals covered by complete qualifying windows."""
    flags = np.asarray(qualifying_endpoints, dtype=bool)
    if flags.ndim != 1 or window_hours < 1:
        raise ValueError('Expected a one-dimensional mask and a positive window length.')
    ends = np.flatnonzero(flags)
    if (ends < window_hours - 1).any():
        raise ValueError('A qualifying window requires complete input context.')
    difference = np.zeros(len(flags) + 1, dtype=np.int64)
    np.add.at(difference, ends - window_hours + 1, 1)
    np.add.at(difference, ends + 1, -1)
    return np.cumsum(difference[:-1]) > 0


def classify(frame):
    good = frame.combined_cf.notna().to_numpy()
    strict = (frame.effective_wind_cf.lt(.2) & frame.effective_solar_cf.lt(.2)).to_numpy()
    long = np.zeros(len(frame),dtype=bool)
    for start,stop in runs(strict):
        if stop-start>24:
            long[start:stop] = True
    roll = frame.combined_cf.rolling(48,min_periods=48).mean()
    cutoff = float(roll.quantile(.05))
    result = {}
    for name, threshold, support, windows, context in (
        (RULES[0],.20,long,np.zeros(len(frame),dtype=bool),1),
        (RULES[1],.06,coverage_from_windows(roll.lt(.06),48),roll.lt(.06),47),
        (RULES[2],cutoff,coverage_from_windows(roll.le(cutoff),48),roll.le(cutoff),47),
    ):
        rows=[]
        for a,b in runs(support):
            event=frame.iloc[a:b]
            if not good[a:b].all():
                raise ValueError('Event incorrectly bridges missing generation.')
            rows.append(dict(definition=name,start_utc=frame.index[a]-pd.Timedelta(hours=1),
                end_utc=frame.index[b-1],start_year=event.year.iloc[0],hours=b-a,
                incomplete_context=a<context or b+context>len(frame)
                    or not good[max(0,a-context):min(len(frame),b+context)].all(),
                qualifying_windows=int(np.asarray(windows)[a:b].sum()),
                lowest_48h_cf=roll.iloc[a:b].min() if context>1 else np.nan,
                valid_demand_hours=int(event.demand_mw_adjusted.notna().sum()),
                peak_demand_mw=event.demand_mw_adjusted.max(),
                peak_net_load_mw=event.net_load_mw.max(),
                net_load_mwh=event.net_load_mw.sum(min_count=b-a)))
        result[name]=(threshold,support,rows)
    return result


def matched_comparison(frame, target, eligible, variable):
    """Compare target hours to eligible non-target hours in their local calendar stratum."""
    keys=['year','month','hour']
    available = variable.notna() & eligible
    control = frame.loc[available & ~target,keys].assign(value=variable)
    means = control.groupby(keys).value.agg(['mean','size']).reset_index()
    chosen = frame.loc[available & target,keys].assign(value=variable).merge(means,on=keys,how='left')
    chosen = chosen.loc[chosen['size'].ge(5)]
    return dict(matched_hours=len(chosen),target_mean=chosen.value.mean(),control_mean=chosen['mean'].mean(),
                difference=(chosen.value-chosen['mean']).mean())


def weather_series(directory,key,expected,variable):
    data = json.loads((directory/f'{key}.json').read_text())
    values = data['hourly']
    idx = pd.DatetimeIndex(pd.to_datetime(values['time'],utc=True))
    if data['utc_offset_seconds']!=0 or idx.has_duplicates or not expected.isin(idx).all():
        raise ValueError(f'Incomplete UTC weather data for {key}.')
    fields=[variable] if variable!='shortwave_radiation' else [variable,'terrestrial_radiation']
    for field in fields:
        if data['hourly_units'][field]!=UNITS[field] or not np.isfinite(values[field]).all():
            raise ValueError(f'Unexpected units or missing weather for {key}, {field}.')
    series=pd.DataFrame({field:values[field] for field in fields},index=idx).reindex(expected)
    if variable=='shortwave_radiation':
        # An explicit daylight screen preserves the seasonal/local-hour control.
        series.loc[series.terrestrial_radiation.le(50),variable]=np.nan
    return series[variable]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('hourly','capacity','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--weather',type=Path)
    parser.add_argument('--weather-sources',type=Path)
    args=parser.parse_args()
    output=args.output
    output.mkdir(parents=True,exist_ok=True)
    grid=load_grid(args.hourly,args.capacity)
    grid[['demand_mw_adjusted','wind_mw_adjusted','solar_mw_adjusted','net_load_mw',
          'effective_wind_cf','effective_solar_cf','combined_cf']].to_csv(output/'hourly_caiso.csv')
    classified=classify(grid)
    peak_threshold=float(grid.demand_mw_adjusted.quantile(.95))
    high=grid.demand_mw_adjusted.ge(peak_threshold).to_numpy()
    gen_ok=grid.combined_cf.notna().to_numpy()
    load_ok=grid.demand_mw_adjusted.notna().to_numpy()
    other=grid.copy()
    for fuel in ('wind','solar'):
        other[f'effective_{fuel}_cf']=other[f'{fuel}_mw_adjusted']/other[f'endyear_{fuel}_mw']
    other['combined_cf']=(other.wind_mw_adjusted+other.solar_mw_adjusted)/(other.endyear_wind_mw+other.endyear_solar_mw)
    sensitivity=classify(other)
    events, summary, annual, weather=[],[],[],[]
    for kind,(threshold,support,catalogue) in classified.items():
        for row in catalogue:
            a,b=grid.index.searchsorted([row['start_utc'],row['end_utc']],side='right')
            row['high_demand_hours']=int(high[a:b].sum())
        events.extend(catalogue)
        match=matched_comparison(grid,support,gen_ok & load_ok,grid.demand_mw_adjusted)
        peak_match=matched_comparison(grid,support,gen_ok & load_ok,pd.Series(high,dtype=float,index=grid.index))
        summary.append(dict(definition=kind,threshold=threshold,events=len(catalogue),
            complete_context_events=sum(not r['incomplete_context'] for r in catalogue),
            hours=int(support.sum()),valid_demand_hours=int((support & load_ok).sum()),
            high_demand_hours=int((support & high).sum()),high_demand_threshold_mw=peak_threshold,
            event_demand_mw=grid.demand_mw_adjusted[support].mean(),
            matched_demand_difference_mw=match['difference'],
            matched_peak_share=peak_match['target_mean'],control_peak_share=peak_match['control_mean'],
            peak_net_load_mw=grid.net_load_mw[support].max(),
            year_end_capacity_events=len(sensitivity[kind][2]),
            longest_joint_low_hours=max((b-a for a,b in runs((grid.effective_wind_cf.lt(.2) &
                                             grid.effective_solar_cf.lt(.2)).to_numpy())),default=0)
                if kind==RULES[0] else None))
        for year in sorted(grid.year.unique()):
            sel=grid.year.eq(year).to_numpy()
            annual.append(dict(year=year,definition=kind,hours=int((sel & support).sum()),
                events=sum(r['start_year']==year for r in catalogue),
                valid_generation_hours=int((sel & gen_ok).sum()),
                high_demand_hours=int((sel & high & support).sum())))
    for name, rows in [('summary',summary),('events',events),('annual',annual)]:
        pd.DataFrame(rows).to_csv(output/f'{name}.csv',index=False)
    print(pd.DataFrame(summary).to_string(index=False))
    if args.weather:
        points=pd.read_csv(args.weather_sources)
        demand_groups=[('top_5pct_demand',high,load_ok)]
        for name,months in [('summer',[6,7,8]),('winter',[12,1,2])]:
            eligible=grid.month.isin(months).to_numpy() & load_ok
            threshold=grid.demand_mw_adjusted[eligible].quantile(.95)
            demand_groups.append((f'top_5pct_{name}_demand',
                                  eligible & grid.demand_mw_adjusted.ge(threshold).to_numpy(),eligible))
        for site in points.itertuples():
            field=WEATHER[site.type]
            series=weather_series(args.weather,site.key,grid.index,field)
            groups=demand_groups.copy() if site.type=='demand' else [
                (kind,support,gen_ok) for kind,(_,support,_) in classified.items()]
            if site.type=='demand':
                for kind,(_,support,_) in classified.items():
                    groups.append((kind,support,gen_ok))
            for label,target,eligible in groups:
                comparisons=matched_comparison(grid,target,eligible,series)
                weather.append(dict(kind=site.type,site=site.name,definition=label,
                    variable=field,units=UNITS[field],**comparisons))
        pd.DataFrame(weather).to_csv(output/'weather.csv',index=False)
        print(pd.DataFrame(weather).query("definition in ['top_5pct_demand','lowest_5pct_combined_48h']").to_string(index=False))


if __name__=='__main__':
    main()
