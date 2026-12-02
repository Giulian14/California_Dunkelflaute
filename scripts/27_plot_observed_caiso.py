"""Render the strongest observed episode and matched weather comparisons."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd
from zoneinfo import ZoneInfo


def set_style():
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                         'text.color':'#223645','axes.labelcolor':'#223645'})


def event_plot(grid, events, output):
    joint = events.loc[events.definition.eq('both_below_20pct_gt24h')]
    combined = events.loc[events.definition.eq('combined_below_6pct_48h')].sort_values('lowest_48h_cf')
    if combined.empty:
        return
    episode = combined.iloc[0]
    begin,end=[pd.Timestamp(episode[k]).tz_convert('America/Los_Angeles') for k in ('start_utc','end_utc')]
    shown = grid.loc[begin-pd.Timedelta(hours=14):end+pd.Timedelta(hours=14)]
    fig, (load, cf) = plt.subplots(2,1,figsize=(11,6),sharex=True,layout='constrained')
    fig.suptitle(f"A {episode.hours:g}-hour wind and solar lull in CAISO",fontsize=18,fontweight='bold')
    for axis in (load, cf):
        axis.axvspan(begin,end,color='#eef3f7',zorder=-2)
        axis.grid(axis='y',alpha=.2)
        axis.set_axisbelow(True)
    load.plot(shown.index,shown.demand_mw_adjusted/1000,label='Observed demand',color='#273449',lw=2)
    load.plot(shown.index,shown.net_load_mw/1000,label='Demand minus wind and solar',color='#987442',lw=2)
    load.axhline(grid.demand_mw_adjusted.quantile(.95)/1000,ls='--',color='#687783',lw=1,
                 label='Top 5% demand threshold, 2019–2025')
    load.set_ylim(shown.net_load_mw.min()/1000-1.0,grid.demand_mw_adjusted.quantile(.95)/1000+3.0)
    load.set_ylabel('GW')
    load.legend(loc='upper left',frameon=False,ncols=2,fontsize=9)
    cf.plot(shown.index,shown.effective_wind_cf,label='Wind',color='#246981',lw=2)
    cf.plot(shown.index,shown.effective_solar_cf,label='Solar',color='#be6734',lw=2)
    cf.axhline(.2,ls='--',lw=1,color='#687783',label='20% threshold')
    for event in joint.itertuples():
        starts=pd.Timestamp(event.start_utc).tz_convert('America/Los_Angeles')
        ends=pd.Timestamp(event.end_utc).tz_convert('America/Los_Angeles')
        if starts<end and ends>begin:
            cf.axvspan(starts,ends,color='#d5e9ed',zorder=-1,label='Both below 20%')
    cf.legend(loc='upper right',frameon=False,ncols=2,fontsize=9)
    cf.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    cf.set_ylabel('Estimated capacity factor')
    cf.xaxis.set_major_formatter(mdates.DateFormatter('%b %d\n%H:%M',tz=ZoneInfo('America/Los_Angeles')))
    cf.set_xlabel('Pacific time, 2019 · Shading on both panels marks the 48-hour-rule episode')
    fig.savefig(output/'CAISO_Dunkelflaute_December_2019.png',dpi=170,facecolor='white')
    plt.close(fig)


def weather_plot(results, output):
    fig, axes = plt.subplots(1,3,figsize=(14,5.2),layout='constrained')
    fig.suptitle('Weather during CAISO renewable lulls and demand peaks',fontsize=18,fontweight='bold')
    for ax,kind,definition,label,title,color in zip(
        axes,('wind','solar','demand'),('lowest_5pct_combined_48h','lowest_5pct_combined_48h','top_5pct_demand'),
        ('Difference in wind speed (m/s)','Difference in irradiance (W/m²)','Difference in air temperature (°C)'),
        ('100 m wind at wind plants','Daylight at solar plants','2 m temperature near demand centers'),
        ('#246981','#be6734','#8a4267'),
    ):
        data=results.loc[results.kind.eq(kind) & results.definition.eq(definition)].copy()
        short = {'McCoy Solar Energy Project Hybrid':'McCoy Solar',
                 'Desert Sunlight 300, LLC':'Desert Sunlight 300',
                 'North Sky River Energy LLC':'North Sky River',
                 'Ocotillo Express LLC':'Ocotillo Express',
                 'Manzana Wind LLC':'Manzana Wind'}
        labels=[short.get(site,site) for site in data.site]
        ax.barh(labels,data.difference,color=color)
        ax.axvline(0,color='#687783',lw=1)
        ax.invert_yaxis()
        ax.set_title(title,fontsize=10,fontweight='bold')
        ax.set_xlabel(label,fontsize=9)
        ax.set_axisbelow(True)
        ax.grid(axis='x',alpha=.18)
    fig.supxlabel('Lulls cover the lowest 5% of 48-hour output windows. Peaks are the top 5% of CAISO demand hours. '
                   'Controls match year, month, and local hour. Sources: EIA and ERA5 via Open-Meteo.',fontsize=9)
    fig.savefig(output/'CAISO_weather_comparison_2019-2025.png',dpi=170,facecolor='white')
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('series','results','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    grid=pd.read_csv(args.series,index_col='utc_interval_end')
    grid.index=pd.to_datetime(grid.index,utc=True).tz_convert('America/Los_Angeles')
    set_style()
    event_plot(grid,pd.read_csv(args.results/'events.csv'),args.output)
    weather_plot(pd.read_csv(args.results/'weather.csv'),args.output)


if __name__=='__main__':
    main()
