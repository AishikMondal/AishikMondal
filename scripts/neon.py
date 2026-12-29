"""Rolling streaks and daily series for the profile."""
import design

def span(start,end):
    if start == end:
        return f"{end.day} {end:%b %Y}"
    fmt = "%b %Y" if start.year != end.year else ("%b" if start.month != end.month else "")
    left = f"{start.day} {start.strftime(fmt)}".rstrip()
    return f"{left} – {end.day} {end:%b %Y}"

def runs(dates,n):
    length=best=current=0
    best_dates="No active days"
    current_dates="No current streak"
    for i,count in enumerate(n):
        length=length+1 if count else 0
        if length and length>=best:
            best=length
            best_dates=span(dates[i-best+1],dates[i])
        if length and i>=len(n)-2:
            current=length
            current_dates=span(dates[i-current+1],dates[i])
    return current,current_dates,best,best_dates

def draw_activity(dates,n):
    current,current_dates,best,best_dates=runs(dates,n)
    d=design.d
    w='#f9faff';g='#b1bdd3';o='#ff9a1a'
    def t(x,y,v,z,c=w,b=500,anchor='middle'):
     return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{z}" fill="{c}" font-weight="{b}">{v}</text>'
    def save(name,W,H,s):
     (d/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Inter,Arial,sans-serif"><rect width="100%" height="100%" fill="#090c14" rx="14"/>{s}</svg>',encoding='utf8')
    s='<defs><radialGradient id="gl"><stop stop-color="#ff7400" stop-opacity=".12"/><stop offset="1" stop-color="#ff7400" stop-opacity="0"/></radialGradient></defs><circle cx="640" cy="155" r="155" fill="url(#gl)"/>'
    s+=t(28,42,'Contribution streak',26,w,700,'start')+t(1248,42,'Trailing 365 days',19,g,500,'end')
    s+='<path d="M421 80V268M859 80V268" stroke="#384050" stroke-width="2"/>'
    for x,value,label,date in [(216,sum(n),'Total contributions',span(dates[0],dates[-1])),(1064,best,'Longest streak',best_dates)]:
     s+=t(x,168,value,59,w,750)+t(x,225,label,27,w,600)+t(x,265,date,21,g)
    for width,opacity in [(20,.035),(12,.09),(7,1)]:
     s+=f'<path d="M621 72 A63 63 0 1 0 659 72" stroke="{o}" stroke-width="{width}" opacity="{opacity}" fill="none" stroke-linecap="round"/>'
    s+='<path fill="#ff901a" d="M640 43 C651 58 658 64 653 75 C648 87 631 87 626 75 Q621 66 632 55 L633 64 Q641 56 640 43"/><path fill="#ffdf63" d="M641 62Q654 80 640 81Q628 79 641 62"/>'
    s+=t(640,152,current,53,w,750)+t(640,232,'Current streak',27,o,700)+t(640,269,current_dates,21,g)
    save('streak',1280,301,s)
    s=t(23,36,'Contribution graph',25,w,700,'start')+t(23,81,span(dates[-30],dates[-1]),20,g,400,'start')+t(612,81,'30 days',19,'#30dfff',600,'end')
    s+='<defs><linearGradient id="ice" x2="0" y2="1"><stop stop-color="#00eaff" stop-opacity=".30"/><stop offset="1" stop-color="#00eaff" stop-opacity="0"/></linearGradient></defs>'
    peak=max(n[-30:])
    step=max(1,(peak+4)//5)
    for i in range(6):
     y=283-33*i
     s+=f'<path d="M54 {y}H610" stroke="#222b3b"/>'+t(36,y+6,i*step,15,g)
    pts=[]
    for i,v in enumerate(n[-30:]):
     x=54+556*i/29;y=283-v*33/step; y=int(y) if y.is_integer() else y
     s+=f'<path d="M{x} 118V283" stroke="#1b2430"/>'
     pts.append(f'{x},{y}')
     if i in [0,5,10,15,20,25,29]:s+=t(x,320,dates[-30+i].day,17,g)
    path='M'+' L'.join(pts)
    s+=f'<path d="{path}V283H54Z" fill="url(#ice)"/><path d="{path}" fill="none" stroke="#effaff" stroke-width="3" stroke-linejoin="round"/>'
    for p in pts:
     x,y=p.split(',')
     s+=f'<circle cx="{x}" cy="{y}" r="3.5" fill="#58eeff"/>'
    if peak:
     x,y=pts[n[-30:].index(peak)].split(',')
     s+=t(int(float(x)),round(float(y))-12,peak,17,'#58eeff',700)
    save('line',640,350,s)
