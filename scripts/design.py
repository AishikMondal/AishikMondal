from pathlib import Path
from html import escape
import re
import xml.etree.ElementTree as ET
a=Path(__file__).resolve().parents[1]/'assets'
d=a/'studio'
d.mkdir(exist_ok=True)
white='#f0f1f5'; gray='#b9c5dc'; black='#090c14'
blue,mint,pink,violet,sand='#30dfff','#00f9bd','#ff5099','#b889ff','#ffc041'
def t(x,y,s,z=21,c=white,b=400,align='start'):
 return f'<text x="{x}" y="{y}" font-size="{z}" font-weight="{b}" fill="{c}" text-anchor="{align}">{escape(s)}</text>'
def save(name,w,h,s):
 r=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Inter, Arial, sans-serif"><rect width="100%" height="100%" rx="14" fill="{black}"/>{s}</svg>'
 ET.fromstring(r)
 (d/(name+'.svg')).write_text(r,encoding='utf8')
def cat(x,y,k):
 rows=['11       11','121     121','12211111221','12222222221','12232223221','12232223221','12222422221',' 122222221 ','  1111111  ','  1444441  ','  1222221  ',' 122222221 ',' 112212211 ']
 return ''.join(f'<rect x="{x+j*k}" y="{y+i*k}" width="{k}" height="{k}" fill="{[black,violet,"#262641",sand,pink][int(n)]}"/>' for i,row in enumerate(rows) for j,n in enumerate(row) if n!=' ')
def line(x,y,w):
 return f'<path d="M{x} {y}h{w}" stroke="#282d3a" stroke-width="1.5"/>'
bio=t(32,54,'Hi, I’m Aishik.',42,white,700)+t(32,94,'Kolkata, India',23,blue)+line(32,120,564)
for i,(label,v,c) in enumerate([('Work','Engineering intern at Zapygo',mint),('Focus','Backend systems and applied AI',violet),('Tools','Python, TypeScript, PostgreSQL',sand),('Community','Cloud & DevOps Lead at GDG RCC',pink)]):
 bio+=t(32,168+i*44,label,19,c,600)+t(169,168+i*44,v,22)
save('about',640,350,bio)
green='#45ff89'
def icon(x,y,path,col,k=1):
 return f'<path transform="translate({x} {y}) scale({k})" d="{path}" stroke="{col}" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
def box(x,y,w,h,r,c):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def dot(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
paths=['M3 5H21V21H3ZM3 10H21M8 3V7M16 3V7M8 15H9M14 15H15','M2 12H7M17 12H22M7 12a5 5 0 1 0 10 0a5 5 0 1 0 -10 0','M5 8V16M3 5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0M3 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0M17 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0M19 16V9Q19 5 15 5H12L15 2M12 5L15 8','M2 3H22V17H11L5 22V17H2ZM8 10L11 13L16 7','M5 2H20V22H5Q2 22 2 19V5Q2 2 5 2M3 18H20M7 7H14','M12 2L15 9L23 10L17 15L19 22L12 18L5 22L7 15L1 10L9 9Z','M5 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0M1 21Q1 14 9 14T17 21M17 4Q24 7 17 11M18 15Q23 16 23 21']
gh='M9 22V18Q9 16 10 16C1 15 3 7 5 6L5 2L9 4Q12 3 15 4L19 2V6C22 9 22 15 14 16Q15 16 15 18V22M9 20Q5 21 3 17'
arr='M5 19L19 5M6 5H19V18'
s=''
for i,(label,path,c) in enumerate(zip(['GitHub','LinkedIn','Portfolio','Résumé'],[gh,'M3 3H21V21H3ZM7 10V17M7 7V7.2M11 10V17M11 13C11 9 17 9 17 13V17','M2 6H22V21H2ZM8 6V3H16V6M2 12H22M12 11V14','M5 2H15L20 7V22H5ZM14 2V8H20M9 12H16M9 16H14'],[white,blue,pink,sand])):
 x=101+i*289
 s+=icon(x,24,path,c,1.25)+t(x+44,47,label,24,c,600)+icon(x+160,29,arr,gray,.8)
 save('link'+str(i),256,78,f'<g transform="translate({32-x} 0)">'+s+'</g>')
 s=''
projects=[('SchemaPulse',mint,'M2 6C2 1 22 1 22 6S2 11 2 6V18C2 23 22 23 22 18V6M2 12C2 17 22 17 22 12',['Inspect PostgreSQL query plans and see','which steps take the most time.'],'PostgreSQL Python FastAPI CLI'),('SignalTrust',violet,'M1 12H6L9 3L12 21L16 7L19 12H23',['Check physiological signals for noise','and score their reliability.'],'Python SciPy NumPy Signal-processing'),('LoveNest',pink,'M12 21L3 12C-3 4 7 0 12 6C17 0 27 4 21 12Z',['A shared desktop space for couples to','send notes and photos in real time.'],'Electron Node.js WebSocket Arduino-UNO-Q'),('RoundUp',blue,'M2 8L12 3L22 8L12 13ZM2 13L12 18L22 13M2 18L12 23L22 18',['Round up everyday purchases and track','how the spare change adds up.'],'Next.js Supabase Recharts')]
for i,(name,c,path,desc,tags) in enumerate(projects):
 s=f'<rect x="2" y="2" width="636" height="261" rx="15" fill="none" stroke="{c}" stroke-opacity=".44" stroke-width="2"/>'+icon(25,23,path,c,1.4)+t(74,51,name,30,white,700)+icon(581,24,arr,c,1.3)
 s+=t(26,95,desc[0],23)+t(26,126,desc[1],23)
 x=25
 for tag in tags.split():
  w=10*len(tag)+31
  s+=box(x,151,w,34,11,'#191f30')+t(x+w/2,174,tag.replace('-',' '),18,c,500,'middle')
  x+=w+9
 s+=icon(25,212,gh,white,1.25)+t(66,235,'GitHub',20,gray,600)
 curve=['M0 38Q40 38 58 24T115 19T165 12T208 3','M0 30Q25 12 45 27T88 18T140 18T208 1','M0 37Q30 35 50 18T100 16T152 17T208 4','M0 38Q26 16 56 25T112 22T164 12T208 1'][i]
 s+=icon(406,207,curve,c,1)
 save(name,640,265,s)
s=t(26,48,'Experience',29,white,700)+box(39,97,3,276,1,'#40495f')
a=t(26,48,'Highlights',29,white,700)+t(612,47,'4× Hackathon Winner',19,sand,600,'end')
for i,(role,date,detail,title,note,c) in enumerate([
 ('GDG RCC','Nov 2026','Cloud & DevOps Lead','Showdown Hackathon','Winner · FinSEWA · NIT Durgapur',sand),
 ('RCCTechz','Oct 2026','AI/ML Lead','Hacktoberfest','Open source · SchemaPulse',mint),
 ('Zapygo Energy','Jul 2026','Engineering intern · Payments and invoicing','Strat-Edge-X','First runner-up · Srijan, Jadavpur University',violet),
 ('Yotta Labs India','May – Jul 2025','Frontend developer · React and Tailwind CSS','Leverage','First runner-up · BESC',blue)]):
 y=105+90*i
 s+=dot(40,y-8,12,'#232939')+dot(40,y-8,6,c)+t(72,y,role,24,c,650)+t(611,y,date,19,gray,400,'end')+t(72,y+32,detail,20)
 badge=['M6 3H18V10Q18 16 12 16T6 10ZM6 6H2Q2 12 7 12M18 6H22Q22 12 17 12M12 16V21M7 21H17',paths[5],'M6 9a6 6 0 1 0 12 0a6 6 0 1 0 -12 0M8 14L6 22L12 19L18 22L16 14'][min(i,2)]
 a+=icon(25,y-15,badge,c,1.35)+t(74,y,title,23,c,650)+t(74,y+32,note,20)
 if i<3:a+=box(74,y+54,535,1,0,'#282d39')
save('experience',640,440,s);save('awards',640,440,a)

tools='''TypeScript JavaScript Python Kotlin HTML5 CSS npm
React Next.js Electron Three.js Vite Tailwind Zod
Node.js Express FastAPI PostgreSQL MongoDB Supabase Razorpay
NumPy SciPy pandas scikit-learn Streamlit Jupyter Arduino
Docker Git Actions Linux Postman Vercel React-Hook-Form'''.split()
import json
icons=json.loads((Path(__file__).with_name('logos.json')).read_text())
brand='409aff ffe629 53baff c271ff ff6036 8890ff ff5056 25dcff ffffff 71efff ffffff b777ff 26d1ff 5e9eff 76e553 ffffff 0aefbd 68b6ff 24ee80 3af99b 548aff 2baaff 759fff f051ae ffab23 ff504b ff822c 16e7e4 299dff ff613e 439eff ffda37 ff703c ffffff ff4c97'.split()
s=t(28,48,'Tools I use',33,white,700)
for i,(tool,logo) in enumerate(zip(tools,icons)):
 x=24+177*(i%7)
 y=75+118*(i//7)
 c="#"+brand[i]
 s+=box(x,y,165,106,13,'#131925')
 s+=f'<path d="{logo}" transform="translate({x+60} {y+14}) scale(1.85)" fill="{c}"/>'
 label={'Actions':'GitHub Actions','React-Hook-Form':'React Hook Form'}.get(tool,tool)
 s+=t(x+82,y+88,label,17 if len(label)>12 else 20,white,550,'middle')
save('stack',1280,678,s)
