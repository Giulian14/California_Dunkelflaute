"""Generate the publication figure gallery from the observed CAISO study inputs."""
import argparse
import calendar
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np
import pandas as pd

import analyze_caiso as study

INK, MUTED, WIND, SOLAR, LOAD, NET = '#182e40','#4d6274','#086b80','#ae601e','#2b3b55','#8d4f78'
BRIGHT, PALE, GRID = '#586da0','#e6f2f5','#dce6ec'
PALETTE = [WIND,SOLAR,BRIGHT]
PACIFIC = ZoneInfo('America/Los_Angeles')
LABELS = ['Joint <20%, >24 h','Combined <6%, 48 h','Lowest 5% of 48 h windows']
SHORT = {'Los Angeles':'Los Angeles','Manzana Wind LLC':'Manzana Wind','Ocotillo Express LLC':'Ocotillo Express',
         'North Sky River Energy LLC':'North Sky River','Desert Sunlight 300, LLC':'Desert Sunlight 300',
         'McCoy Solar Energy Project Hybrid':'McCoy Solar'}
FIGURES = Path(__file__).resolve().parents[1]/'results'
S = 'Source: EIA-930 and EIA-860. CAISO reporting footprint, 2019–2025.'
W = 'Source: ERA5 via Open-Meteo, paired with EIA-930. Controls match year, month and Pacific clock hour.'


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'text.color':INK,'axes.labelcolor':INK,
        'axes.titlecolor':INK,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GRID,
        'xtick.color':MUTED,'ytick.color':MUTED,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.65,
        'axes.axisbelow':True,'figure.facecolor':'white','axes.facecolor':'white','legend.frameon':False,
        'savefig.facecolor':'white','axes.titleweight':'bold'})


def canvas(title, subtitles='', shape=(1,1), size=(11,5.4), **kwargs):
    fig, axes = plt.subplots(*shape,figsize=size,layout='constrained',squeeze=False,**kwargs)
    fig.suptitle(title+('\n'+subtitles if subtitles else ''),fontsize=16,fontweight='bold',ha='left',x=.015)
    return fig,axes.ravel()


def save(fig,out,filename,source=S):
    fig.supxlabel(source,fontsize=8.5,color=MUTED)
    fig.savefig(out/(filename+'.png'),dpi=155)
    plt.close(fig)


def pct(ax, axis='y'):
    getattr(ax,axis+'axis').set_major_formatter(PercentFormatter(1,decimals=0))


def pretty(name):
    return SHORT.get(name,name)


def site_map(points,out):
    g, (ax,) = canvas('Where the weather was sampled','Ten generating sites and five metro-area temperature points',size=(10,7))
    outline=json.loads((FIGURES/'geometry/california_outline.geojson').read_text())
    for polygon in outline['geometry']['coordinates']:
        xy=np.array(polygon[0]); ax.fill(xy[:,0],xy[:,1],color='#f2f4ef',edgecolor='#8c9c96',zorder=0,lw=.9)
    keys = {'wind':(WIND,'^','Wind plant'),'solar':(SOLAR,'s','Solar plant'),'demand':(NET,'o','Metro area')}
    for kind,(color,marker,label) in keys.items():
        q=points.loc[points.type.eq(kind)]
        ax.scatter(q.actual_longitude,q.actual_latitude,s=55,color=color,marker=marker,edgecolor='white',lw=.7,label=label,zorder=3)
    ax.set(xlim=(-125,-113.9),ylim=(32.2,42.4),xlabel='Longitude (°)',ylabel='Latitude (°)')
    ax.set_aspect(1/np.cos(np.deg2rad(37)))
    ax.legend(loc='upper right')
    save(g,out,'01_weather_site_map','Points: ERA5 grid locations via Open-Meteo. Outline: U.S. Census Bureau TIGERweb. The outline shows California.')


def generation_figures(grid, out):
    g,(ax,)=canvas('Solar nameplate capacity grew much faster than wind')
    months=grid.groupby(['year','month'])[['wind_mw','solar_mw']].first()
    date=pd.to_datetime([f'{yr}-{mo:02d}-01' for yr,mo in months.index])
    for name,c,col in [('Wind',WIND,'wind_mw'),('Solar',SOLAR,'solar_mw')]:
        ax.step(date,months[col]/1000,where='post',lw=2.3,color=c,label=name)
    ax.set(ylabel='Estimated operating nameplate capacity (GW)',ylim=(0,None))
    ax.legend(loc='upper left');save(g,out,'02_monthly_capacity')

    g,(left,right)=canvas('Wind and solar generation in the CAISO record',shape=(1,2))
    cols=['wind_mw_adjusted','solar_mw_adjusted','demand_mw_adjusted']
    valid=grid.dropna(subset=cols)
    a=valid.groupby('year')[cols].sum()/1e6
    dates=a.index.to_numpy()
    left.bar(dates-.18,a[cols[0]],width=.36,color=WIND,label='Wind')
    left.bar(dates+.18,a[cols[1]],width=.36,color=SOLAR,label='Solar')
    left.set(ylabel='Generation (TWh)');left.legend()
    right.plot(dates,(a[cols[0]]+a[cols[1]])/a[cols[2]],marker='o',color=NET,lw=2.3)
    right.set(ylabel='Wind + solar generation / demand',title='Share of demand')
    pct(right)
    save(g,out,'03_annual_energy_and_demand_share',S+' Totals use hours with all three series present.')

    g,axes=canvas('Seasonal and year-to-year generation patterns',shape=(2,1),sharex=True,size=(11,7))
    monthly=grid.groupby(['year','month'])[['effective_wind_cf','effective_solar_cf']].mean()
    dates=pd.to_datetime([f'{yr}-{mo:02d}-01' for yr,mo in monthly.index])
    for ax,col,c,title in zip(axes,monthly.columns,[WIND,SOLAR],['Wind','Solar']):
        ax.plot(dates,monthly[col],marker='.',lw=1.8,color=c)
        ax.set(ylabel='Mean capacity factor',ylim=(0,None),title=title);pct(ax)
    save(g,out,'04_monthly_capacity_factors')

    g,axes=canvas('How wind and solar change the daily demand profile',
                 'Median GW for each Pacific clock hour and month',shape=(1,3),size=(14,5.2),sharey=True)
    columns=['demand_mw_adjusted','net_load_mw']
    common=grid.dropna(subset=columns+['wind_mw_adjusted','solar_mw_adjusted']).copy()
    common['renewable_mw']=common.wind_mw_adjusted+common.solar_mw_adjusted
    matrices=[common.pivot_table(index='month',columns='hour',values=c,aggfunc='median')/1000 for c in (*columns,'renewable_mw')]
    vmax=max(m.to_numpy().max() for m in matrices[:2])
    for i,(ax,m,title) in enumerate(zip(axes,matrices,['Demand','Demand minus wind and solar','Wind and solar generation'])):
        ax.grid(False)
        img=ax.imshow(m,aspect='auto',cmap='YlGnBu',origin='lower',vmin=0,vmax=vmax if i<2 else m.to_numpy().max())
        ax.set(title=title,xlabel='Pacific hour',xticks=[0,6,12,18,23],yticks=range(12),
               yticklabels=list(calendar.month_abbr)[1:])
        g.colorbar(img,ax=ax,shrink=.78,label='GW')
    save(g,out,'05_demand_and_generation_heatmaps',S+' The generation panel uses its own color scale.')

    g,(ax,)=canvas('Evening net load depends on the season',
                   'Median and middle 50% of net load by Pacific clock hour')
    for color,(label,months) in zip([BRIGHT,WIND,SOLAR,NET],
            [('Winter',[12,1,2]),('Spring',[3,4,5]),('Summer',[6,7,8]),('Fall',[9,10,11])]):
        q=grid.loc[grid.month.isin(months)].groupby('hour').net_load_mw.quantile([.25,.5,.75]).unstack()/1000
        ax.plot(q.index,q[.5],color=color,lw=2,label=label)
        ax.fill_between(q.index,q[.25],q[.75],alpha=.10,color=color)
    ax.set(xlabel='Pacific clock hour',ylabel='Demand minus wind and solar (GW)',xticks=range(0,24,3));ax.legend(ncol=4)
    save(g,out,'06_seasonal_net_load_profiles')


def event_figures(grid,events,annual,out):
    g,axes=canvas('When the observed CAISO lulls occurred',
                  'Each row uses a different event definition. Episodes can overlap.',shape=(3,1),size=(11,6.1),sharex=True)
    for ax,rule,label,c in zip(axes,study.RULES,LABELS,PALETTE):
        e=events.loc[events.definition.eq(rule)]
        widths=(e.end-e.start)/pd.Timedelta(days=1)
        ax.barh(np.zeros(len(e)),widths,left=mdates.date2num(e.start),height=.52,color=c)
        ax.scatter(e.start,np.zeros(len(e)),s=12,color=c,marker='|')
        ax.set(title=f'{label}   ·   {len(e)} episodes',yticks=[],ylim=(-.45,.45))
        ax.grid(axis='y',visible=False)
    axes[-1].xaxis.set_major_locator(mdates.YearLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    axes[-1].set_xlim(pd.Timestamp('2019-01-01',tz='UTC'),pd.Timestamp('2026-01-01',tz='UTC'))
    save(g,out,'07_event_timeline')

    g,axes=canvas('Annual event counts and exposure',shape=(2,3),size=(13,7.1),sharex=True)
    for i,(rule,label,c) in enumerate(zip(study.RULES,LABELS,PALETTE)):
        a=annual.loc[annual.definition.eq(rule)]
        for j,(col,ylabel) in enumerate([('events','Episodes starting'),('hours','Event hours')]):
            ax=axes[j*3+i]
            ax.bar(a.year,a[col],color=c,width=.62)
            ax.set(ylabel=ylabel,xticks=[2019,2021,2023,2025],ylim=(0,None))
            if j==0:
                ax.set_title(label,fontsize=10)
                ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    save(g,out,'08_annual_counts_and_hours',S+' Each panel has its own vertical scale.')

    g,(ax,)=canvas('The lowest-output windows clustered in the cool season',
                   'Month of onset for the three event definitions')
    x=np.arange(1,13)
    for j,(rule,label,c) in enumerate(zip(study.RULES,LABELS,PALETTE)):
        e=events.loc[events.definition.eq(rule)]
        month=e.start.dt.tz_convert(PACIFIC).dt.month
        ax.bar(x+(j-1)*.23,month.value_counts().reindex(x,fill_value=0),width=.21,color=c,label=label)
    ax.set(xticks=x,xticklabels=list(calendar.month_abbr)[1:],ylabel='Episode onsets');ax.legend()
    save(g,out,'09_month_of_event_onset')

    g,(ax,)=canvas('How long low-output episodes lasted',
                   'Duration is the full merged hourly support for each episode')
    for i,(rule,c) in enumerate(zip(study.RULES,PALETTE)):
        e=events.loc[events.definition.eq(rule)]
        # Spread same-row markers deterministically, without changing durations.
        offset=.17*np.sin(np.arange(len(e))*2.39996)
        ax.scatter(e.hours,i+offset,s=36,alpha=.78,c=c,edgecolors='white',lw=.55)
    ax.set(xlabel='Episode duration (hours)',yticks=range(3),yticklabels=LABELS)
    ax.invert_yaxis()
    save(g,out,'10_event_duration')

    rolling=grid.combined_cf.rolling(48,min_periods=48).mean().dropna().sort_values().to_numpy()
    x=np.linspace(0,1,len(rolling))
    g,axes=canvas('Distribution of 48-hour combined capacity factors',
                   'The low-output tail is expanded at right',shape=(1,2),size=(12,5))
    for ax in axes:
        ax.plot(x,rolling,c=WIND,lw=2.4);pct(ax);pct(ax,'x')
        ax.axhline(.06,ls='--',color=SOLAR,lw=1.2,label='6% capacity-factor threshold')
        ax.axvline(.05,ls=':',color=BRIGHT,lw=1.3,label='Lowest 5% of windows')
        ax.set(xlabel='Percentile of complete 48-hour windows',ylabel='48-hour mean capacity factor',ylim=(0,None))
    axes[1].set(xlim=(0,.15),ylim=(0,rolling[int(.15*(len(rolling)-1))]*1.15))
    axes[1].legend(loc='lower right',fontsize=8.4)
    save(g,out,'11_rolling_capacity_factor_distribution')

    g,axes=canvas('Wind and solar output by hour',
                   'Daylight means at least one solar site passes the ERA5 daylight threshold',shape=(1,2),size=(11,5.2))
    valid=grid.dropna(subset=['effective_wind_cf','effective_solar_cf'])
    for ax,day in zip(axes,[False,True]):
        e=valid.loc[valid.daylight.eq(day)]
        h=ax.hexbin(e.effective_wind_cf,e.effective_solar_cf,gridsize=42,bins='log',mincnt=1,
                    cmap='viridis',extent=(-.022,1,-.022,1))
        for line in (ax.axhline,ax.axvline): line(.20,color=SOLAR,ls='--',lw=1.25)
        ax.set(title='Daylight' if day else 'Night and very low sun',xlabel='Wind capacity factor',ylabel='Solar capacity factor')
        pct(ax);pct(ax,'x');g.colorbar(h,ax=ax,label='Hours per bin')
    save(g,out,'12_joint_wind_solar_output',S+' The daylight mask uses ERA5 at solar sites. Color scales differ. EIA net output includes reported hybrid generation.')


def weather_figures(grid, events, points, weather, comparisons, rule_masks, out):
    # Measure each strict event against the same non-event control pool.
    strict=events.loc[events.definition.eq(study.RULES[0])].reset_index(drop=True)
    weather_types=['wind','solar']
    g,axes=canvas('Both December 2019 events had weaker wind and less daylight irradiance',
                   shape=(1,2),size=(13,5.4))
    for ax,kind,label in zip(axes,weather_types,['Wind speed at 100 m (m/s)','Daylight irradiance (W/m²)']):
        sel=points.loc[points.type.eq(kind)]
        y=np.arange(len(sel))
        for j,event in strict.iterrows():
            mask=(grid.index>event.start)&(grid.index<=event.end)
            differences=[study.matched_comparison(grid,mask,grid.combined_cf.notna().to_numpy() & (~rule_masks[0]|mask),
                                                  weather[site.key])['difference'] for site in sel.itertuples()]
            ax.barh(y+(j-.5)*.34,differences,height=.29,color=PALETTE[j],
                    label=f'Dec {event.start.day}–{event.end.day} · {event.hours} h')
        ax.set(yticks=y,yticklabels=[pretty(s) for s in sel.name],xlabel='Event minus matched non-event hours',title=label)
        ax.axvline(0,color=MUTED,lw=.8);ax.invert_yaxis()
    handles, labels = axes[0].get_legend_handles_labels()
    g.legend(handles,labels,loc='outside upper right',ncols=2,fontsize=9)
    save(g,out,'13_weather_during_both_strict_events',W+' Irradiance uses daylight hours only.')

    g,axes=canvas('Weather during the broader set of 50 renewable lulls',shape=(1,2),size=(12.5,5.2))
    for ax,kind,label,c in zip(axes,weather_types,['100 m wind speed (m/s)','Daylight irradiance (W/m²)'],[WIND,SOLAR]):
        s=comparisons.loc[comparisons.kind.eq(kind)&comparisons.definition.eq(study.RULES[2])]
        ax.barh([pretty(n) for n in s.site],s.difference,color=c)
        ax.set(xlabel='Event minus matched non-event hours',title=label)
        ax.axvline(0,color=MUTED,lw=.8);ax.invert_yaxis()
    save(g,out,'14_weather_during_exploratory_lulls',W)

    g,axes=canvas('Weather traces across the two strict events',
                  'Lines show the mean across five plants per technology. Bands span the sampled sites.',
                  shape=(2,2),size=(13,7.4),sharex='col')
    for j,event in strict.iterrows():
        dates=grid.index[(grid.index>event.start-pd.Timedelta(hours=18))&(grid.index<=event.end+pd.Timedelta(hours=18))]
        local=dates.tz_convert(PACIFIC)
        for i,(kind,col,c,label) in enumerate([('wind','wind_speed_100m',WIND,'Wind speed (m/s)'),
                                              ('solar','shortwave_radiation',SOLAR,'Irradiance (W/m²)')]):
            ax=axes[i*2+j]
            keys=points.loc[points.type.eq(kind),'key']
            matrix=pd.concat([weather[key+'_all_hours'].loc[dates] for key in keys],axis=1)
            ax.fill_between(local,matrix.min(axis=1),matrix.max(axis=1),color=c,alpha=.16)
            ax.plot(local,matrix.mean(axis=1),color=c,lw=2)
            ax.axvspan(event.start.tz_convert(PACIFIC),event.end.tz_convert(PACIFIC),color=PALE,zorder=-2)
            ax.set(ylabel=label)
            if i==0: ax.set_title(f'Dec {event.start.day}–{event.end.day} · {event.hours} h')
            ax.xaxis.set_major_locator(mdates.DayLocator(tz=PACIFIC))
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d',tz=PACIFIC))
    save(g,out,'15_event_weather_time_series','Source: ERA5 via Open-Meteo. Time is Pacific. Shading marks the strict low-output intervals.')

    g,(ax,)=canvas('The temperature signal at CAISO demand peaks differs by season',
                   'Each bar compares high-load hours with matched comparison hours',size=(11,5.6))
    s=comparisons.loc[comparisons.kind.eq('demand')]
    defs=['top_5pct_demand','top_5pct_summer_demand','top_5pct_winter_demand']
    a=s.loc[s.definition.isin(defs)].pivot(index='site',columns='definition',values='difference')
    cities=points.loc[points.type.eq('demand'),'name']
    a=a.reindex(cities);y=np.arange(len(a))
    for i,(d,legend,c) in enumerate(zip(defs,['All year','Summer only','Winter only'],[NET,SOLAR,WIND])):
        ax.barh(y+(i-1)*.24,a[d],height=.22,label=legend,color=c)
    ax.set(yticks=y,yticklabels=a.index,xlabel='Difference in 2 m temperature (°C)')
    ax.axvline(0,color=MUTED,lw=1);ax.invert_yaxis();ax.legend(loc='upper left',bbox_to_anchor=(1.01,1))
    save(g,out,'16_temperature_at_demand_peaks',W+' The peak screen uses the top 5% of demand for the indicated period.')

    g,axes=canvas('How temperature and CAISO demand moved together',
                   'Coincident hours by local season, with a mean across five metro weather points',
                   shape=(1,2),size=(12,5.5),sharey=True)
    keys=points.loc[points.type.eq('demand'),'key']
    temp=pd.concat([weather[key] for key in keys],axis=1).mean(axis=1)
    for ax,season,months in zip(axes,['Winter','Summer'],[[12,1,2],[6,7,8]]):
        v=grid.month.isin(months)&grid.demand_mw_adjusted.notna()
        hexes=ax.hexbin(temp[v],grid.demand_mw_adjusted[v]/1000,gridsize=37,bins='log',mincnt=1,cmap='viridis')
        ax.set(title=season,xlabel='Mean of five metro 2 m temperatures (°C)')
        g.colorbar(hexes,ax=ax,label='Hours per bin')
    axes[0].set_ylabel('Observed demand (GW)')
    save(g,out,'17_temperature_and_demand','Sources: EIA-930 and ERA5 via Open-Meteo. Metro temperatures are equally weighted. Reported demand values are retained.')


def demand_figures(grid,events,rule_masks,out):
    limit=grid.demand_mw_adjusted.quantile(.95)/1000
    g,(ax,)=canvas('The renewable lulls stayed below the highest system-demand hours',
                   'Distributions use the same hourly demand series')
    for mask,name,c in [(np.ones(len(grid),dtype=bool),'All hours',LOAD),
                        (rule_masks[2], 'Hours in the 50 exploratory lulls',BRIGHT),
                        (rule_masks[0], 'Hours in the two strict events',WIND)]:
        a=np.sort(grid.demand_mw_adjusted[mask].dropna().to_numpy()/1000)
        ax.plot(a,np.arange(1,len(a)+1)/len(a),color=c,lw=2,label=name)
    ax.axvline(limit,color=SOLAR,ls='--',label=f'Top 5% begins at {limit:.2f} GW')
    ax.set(xlabel='Observed demand (GW)',ylabel='Fraction of hours at or below demand');pct(ax)
    ax.legend(loc='lower right')
    save(g,out,'18_demand_during_renewable_lulls')

    g,(ax,)=canvas('Duration curves for demand and demand after wind and solar',
                   'Hours are ranked separately by each series')
    for name,col,c in [('Demand','demand_mw_adjusted',LOAD),('Demand minus wind and solar','net_load_mw',NET)]:
        x=grid.dropna(subset=['net_load_mw'])[col].sort_values(ascending=False).to_numpy()/1000
        ax.plot(np.linspace(0,1,len(x)),x,lw=2,color=c,label=name)
    ax.set(xlabel='Fraction of hours exceeding a given value',ylabel='GW');pct(ax,'x');ax.legend()
    save(g,out,'19_demand_duration_curves',S+' Uses hours with generation and demand both available.')

    g,(ax,)=canvas('Duration and peak net load of each renewable lull',
                   'Longer lulls can still occur at modest levels of system demand')
    for rule,label,color,marker in zip(study.RULES,LABELS,PALETTE,['D','s','o']):
        e=events.loc[events.definition.eq(rule)]
        ax.scatter(e.hours,e.peak_net_load_mw/1000,label=label,color=color,marker=marker,s=48,
                   edgecolors='white',lw=.55,alpha=.92)
    ax.set(xlabel='Episode duration (hours)',ylabel='Peak demand minus wind and solar (GW)')
    ax.legend()
    save(g,out,'20_duration_and_peak_net_load')


def case_figure(grid,events,out):
    strict=events.loc[events.definition.eq(study.RULES[0])]
    combined=events.loc[events.definition.eq(study.RULES[1])]
    g,axes=canvas('The two observed Dunkelflaute episodes in December 2019',
                   'Power-system conditions from EIA-930, shown in Pacific time',
                   shape=(2,2),sharex='col',size=(13,7.1))
    for j,event in enumerate(strict.itertuples()):
        left=event.start-pd.Timedelta(hours=20)
        right=event.end+pd.Timedelta(hours=18)
        s=grid.loc[left:right].copy()
        s.index=s.index.tz_convert(PACIFIC)
        for i in range(2):
            ax=axes[i*2+j]
            for e in combined.itertuples():
                if e.start<right and e.end>left:
                    ax.axvspan(e.start.tz_convert(PACIFIC),e.end.tz_convert(PACIFIC),color='#eff1f7',zorder=-3)
            ax.axvspan(event.start.tz_convert(PACIFIC),event.end.tz_convert(PACIFIC),color=PALE,zorder=-2)
            ax.xaxis.set_major_locator(mdates.DayLocator(tz=PACIFIC))
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d',tz=PACIFIC))
        a,b=axes[j],axes[j+2]
        a.set(title=f'Dec {event.start.day}–{event.end.day} · {event.hours} h',ylabel='GW',
              ylim=(s.net_load_mw.min()/1000-1,grid.demand_mw_adjusted.quantile(.95)/1000+4))
        a.plot(s.index,s.demand_mw_adjusted/1000,color=LOAD,lw=2,label='Demand')
        a.plot(s.index,s.net_load_mw/1000,color=NET,lw=2,label='Demand minus wind and solar')
        a.axhline(grid.demand_mw_adjusted.quantile(.95)/1000,color=MUTED,ls='--',lw=.9,label='Top 5% demand threshold')
        b.set(ylabel='Estimated capacity factor',ylim=(-.04,max(.55,s.effective_solar_cf.max()+.18)))
        b.plot(s.index,s.effective_wind_cf,color=WIND,lw=2,label='Wind')
        b.plot(s.index,s.effective_solar_cf,color=SOLAR,lw=2,label='Solar')
        b.axhline(.2,color=MUTED,ls='--',lw=.9,label='20% threshold');pct(b)
    axes[0].legend(loc='upper left',fontsize=8,ncol=2)
    axes[2].legend(loc='upper left',fontsize=8,ncol=3)
    save(g,out,'21_december_2019_case_studies',
         S+' Blue shading: joint <20% episodes. Lavender shading: the 72-hour combined-output episode.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('hourly','capacity','weather','weather-sources','tables','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    style();args.output.mkdir(parents=True,exist_ok=True)
    grid=study.load_grid(args.hourly,args.capacity)
    events=pd.read_csv(args.tables/'events.csv')
    events['start']=pd.to_datetime(events.start_utc,utc=True)
    events['end']=pd.to_datetime(events.end_utc,utc=True)
    annual=pd.read_csv(args.tables/'annual.csv')
    comparisons=pd.read_csv(args.tables/'weather.csv')
    points=pd.read_csv(args.weather_sources)
    weather={}
    for site in points.itertuples():
        var=study.WEATHER[site.type]
        weather[site.key]=study.weather_series(args.weather,site.key,grid.index,var)
        if site.type=='solar':
            packet=json.loads((args.weather/f'{site.key}.json').read_text())['hourly']
            raw=pd.Series(packet[var],index=pd.to_datetime(packet['time'],utc=True))
            weather[site.key+'_all_hours']=raw.reindex(grid.index)
        elif site.type=='wind':
            weather[site.key+'_all_hours']=weather[site.key]
    solar_keys=points.loc[points.type.eq('solar'),'key']
    grid['daylight']=pd.concat([weather[key].notna() for key in solar_keys],axis=1).any(axis=1)
    masks=[items[1] for items in study.classify(grid).values()]
    site_map(points,args.output)
    generation_figures(grid,args.output)
    event_figures(grid,events,annual,args.output)
    weather_figures(grid,events,points,weather,comparisons,masks,args.output)
    demand_figures(grid,events,masks,args.output)
    case_figure(grid,events,args.output)


if __name__=='__main__':
    main()
