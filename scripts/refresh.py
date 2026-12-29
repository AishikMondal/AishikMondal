"""Render only from validated dates and aggregate public profile totals."""
from datetime import datetime, timedelta, timezone
import dashboard as api
from design import save, t, cat, icon, paths, box, white, gray, green, blue, mint, pink, sand, violet

from neon import draw_activity, runs

def render(now,daily,counts,language_svg):
    dates=[now.date()-timedelta(days=i) for i in reversed(range(365))]
    if (len(counts) != 7 or set(dates) != set(daily)
            or any(type(n) is not int or n < 0 for n in [*counts, *daily.values()])
            or sum(daily.values()) != counts[0]):
        raise ValueError('Incomplete calendar or inconsistent metrics. Retaining previous publication.')
    series = [daily[day] for day in dates]
    draw_activity(dates, series)
    iso=api.render_calendars(daily)[1]
    for key,source,title,h in [('isometric',iso,'A year of contributions',286),('monthly',api.render_monthly(daily),'Monthly activity',350),('languages',language_svg,'Languages by code volume',350)]:
        header_end = source.index('/>', source.index('cx="616" cy="26"')) + 2
        body = source[header_end:source.rindex('</svg>')]
        for before,after in zip('#11262b #105440 #168568 #2ac88b #46ffbb #125143 #0b302d #9bbfc3 #64e8f7'.split(),['#1b3340','#168256','#1fe37b','#6af79b','#baff9c' if key=='isometric' else mint,'#0bab53','#04653b',gray,green if key=='monthly' else blue]):
            body=body.replace(before,after)
        body=body.replace('#ff91c6',mint).replace('#8acaff',blue).replace('GitHub language bytes  /  ','Public repositories   ·   ').replace('BYTES','Bytes')
        if key=='isometric':
            body=body.replace('font-size="20"','font-size="12"').replace('Relative height  /  Peak day:','Peak day  ·')
            body+=cat(538,49,4)+t(600,62,'✦',14,sand)+t(522,86,'✦',11,pink)
        if key=='monthly':
            body='<g transform="translate(0 29)">'+body.replace('Calendar contributions per month','Contributions per month')+'</g>'
        save(key,640,h,t(22,36,title,21 if key=='isometric' else 25,white,700)+body)
    s=t(25,38,'GitHub activity',25,white,700)+t(1250,37,now.strftime('365 days   /   %d %b %Y   ·   %H:%M UTC'),18,gray,400,'end')
    for i,(label,num,c) in enumerate(zip(['Active days','Commits','Pull requests','Reviews','Public repos','Stars earned','Followers'],[sum(map(bool,daily.values()))]+counts[1:],[green,blue,violet,mint,sand,blue,pink])):
     x=27+181*i
     s+=icon(x,72,paths[i],c,1.22)+t(x+43,99,str(num),35,c,700)+t(x,135,label,21)
    save('stats',1280,162,s)
    days=[sum(n for day,n in daily.items() if day.weekday()==i) for i in range(7)]

    s=t(23,36,'Contributions by weekday',25,white,700)+t(23,81,'No active days' if not sum(days) else 'Most active on '+['Mondays','Tuesdays','Wednesdays','Thursdays','Fridays','Saturdays','Sundays'][days.index(max(days))],20,gray)
    for i,v in enumerate(days):
     x=67+84*i
     h=v/(max(days) or 1)*153
     s+=box(x-21,286-h,42,h,6,green if v==max(days) else ['#13e9bd','#12deeb','#41ccff','#709dff','#9d80ff','#e86aff','#ff5099'][i])+t(x,275-h,str(v),19,white,600,'middle')+t(x,320,'Mon Tue Wed Thu Fri Sat Sun'.split()[i],19,gray,400,'middle')
    save('engineering',640,350,s)

    current, _, longest, _ = runs(dates, series)
    print(f'UTC window {dates[0]} through {dates[-1]}: {len(series)} days, '
          f'{sum(map(bool, series))} active, {sum(series)} contributions.')
    print(f'30-day window {dates[-30]} through {dates[-1]}: {sum(series[-30:])} contributions. '
          f'Current streak: {current} days. Longest streak: {longest} days.')

def main():
    now=datetime.now(timezone.utc)
    data=api.collect(now)
    if data['scanned'] != data['eligible']:
        raise ValueError('Incomplete public language coverage. Retaining previous publication.')
    activity=data['activity']
    repos=data['repos']
    raw=activity['days'] or {}
    daily={day:n for day,n in raw.items() if 0 <= (now.date()-day).days < 365}
    counts=[activity[k] for k in ('contributions','commits','pulls','reviews')]
    counts.extend([len(repos),sum(repo['stargazers_count'] for repo in repos if not repo['fork']),data['followers']])
    render(now,daily,counts,api.render_languages(data['languages'],data['scanned'],data['eligible']))

if __name__=='__main__':
    main()
