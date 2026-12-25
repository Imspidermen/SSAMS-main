from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

ROOT=Path(__file__).resolve().parent
FONT='C:/Windows/Fonts/times.ttf'
BOLD='C:/Windows/Fonts/timesbd.ttf'

class Canvas:
    def __init__(self,w=2200,h=1350):
        self.im=Image.new('RGB',(w,h),'white')
        self.d=ImageDraw.Draw(self.im)
        self.f=ImageFont.truetype(FONT,42)
        self.s=ImageFont.truetype(FONT,40)
        self.b=ImageFont.truetype(BOLD,42)
    def text(self,x,y,t,font=None,center=False):
        f=font or self.f
        if center:
            b=self.d.multiline_textbbox((0,0),t,font=f,spacing=4,align='center')
            self.d.multiline_text((x-(b[2]-b[0])/2,y-(b[3]-b[1])/2-b[1]),t,font=f,fill='black',spacing=4,align='center')
        else: self.d.text((x,y),t,font=f,fill='black')
    def rect(self,box,t,rounded=False):
        if rounded: self.d.rounded_rectangle(box,radius=38,outline='black',width=5)
        else: self.d.rectangle(box,outline='black',width=5)
        self.text((box[0]+box[2])/2,(box[1]+box[3])/2,t,self.b,True)
    def arrow(self,pts):
        self.d.line(pts,fill='black',width=5)
        (a,b),(x,y)=pts[-2:]
        ang=math.atan2(y-b,x-a)
        self.d.polygon([(x,y),(x-26*math.cos(ang-.4),y-26*math.sin(ang-.4)),
                        (x-26*math.cos(ang+.4),y-26*math.sin(ang+.4))],fill='black')
    def save(self,name):
        p=ROOT/(name+'.png'); self.im.save(p,dpi=(300,300)); return p

def context():
    c=Canvas(2200,1180)
    c.d.ellipse((860,350,1340,830),outline='black',width=5)
    c.text(1100,590,'0\nSSAMS',c.b,True)
    c.rect((25,355,410,510),'E1  Admin')
    c.rect((25,670,410,825),'E2  Teacher')
    c.rect((1780,515,2170,665),'E3  Student')
    c.arrow([(410,405),(930,420)])
    c.text(655,365,'Academic data',c.s,True)
    c.arrow([(886,480),(410,480)])
    c.text(650,520,'Status / reports',c.s,True)
    c.arrow([(410,700),(886,700)])
    c.text(645,660,'Session settings',c.s,True)
    c.arrow([(930,760),(410,760)])
    c.text(660,800,'Roster / status',c.s,True)
    c.arrow([(1780,550),(1340,550)])
    c.text(1560,505,'Location / images',c.s,True)
    c.arrow([(1340,630),(1780,630)])
    c.text(1560,670,'Mark result / history',c.s,True)
    return c.save('dfd0')

def level1():
    c=Canvas(2200,1600)
    rows=[
      ('E1–E3 Users','1.0  Authenticate\nand authorize','D1  Users','Credentials','Account / token state','Token updates'),
      ('E1  Admin','2.0  Maintain academics\nand policy','D2  Academics / policy','Manage requests','Profiles / assignments','Academic changes'),
      ('E2  Teacher','3.0  Manage\nclass sessions','D3  Sessions','Session settings','Session / roster data','Session changes'),
      ('E3  Student','4.0  Enroll, verify\nand mark attendance','D4 / D5\nProfiles / marks','Location / frames','Profile / attempt data','Attempt / mark'),
      ('E1–E3 Users','5.0  Retrieve\nreports / history','D5  Records / audit','Report filters','Report rows','Report query')]
    for i,(actor,proc,store,req,resp,write) in enumerate(rows):
        y=30+i*310
        c.rect((20,y+85,355,y+205),actor)
        c.rect((770,y+55,1410,y+235),proc,True)
        # Open-ended data store symbol
        c.d.line((1790,y+70,2170,y+70),fill='black',width=5)
        c.d.line((1790,y+220,2170,y+220),fill='black',width=5)
        c.d.line((1790,y+70,1790,y+220),fill='black',width=5)
        c.text(1980,y+145,store,c.s,True)
        c.arrow([(355,y+110),(770,y+110)])
        c.text(560,y+68,req,c.s,True)
        c.arrow([(770,y+185),(355,y+185)])
        c.text(560,y+225,'Response',c.s,True)
        c.arrow([(1410,y+110),(1790,y+110)])
        c.text(1600,y+68,write,c.s,True)
        c.arrow([(1790,y+185),(1410,y+185)])
        c.text(1600,y+225,resp,c.s,True)
    return c.save('dfd1')

def level2():
    c=Canvas(2200,1780)
    rows=[
      ('4.1  Check eligibility\nand location','Session ID / location','Location result',
       [('D2  Academics','Enrollment data',False),('D3  Sessions','Session state',False),
        ('D4  Attempts','New attempt',True)]),
      ('4.2  Verify face\nidentity','Attempt ID / image','Match result',
       [('D4  Profiles / attempts','References / state',False),
        ('D4  Profiles / attempts','Face result',True)]),
      ('4.3  Check head\nmovement and blink','Attempt ID / frames','Motion result',
       [('D4  Attempts','Face / location state',False),
        ('D4  Attempts','Motion results',True)]),
      ('4.4  Record\nattendance','Attempt ID','Mark result',
       [('D3  Sessions','Session state',False),('D4  Attempts','Verified state',False),
        ('D5  Records / audit','Record / audit',True)])]
    for i,(proc,request,response,stores) in enumerate(rows):
        y=25+i*440
        c.rect((20,y+140,345,y+265),'E3  Student')
        c.rect((750,y+75,1280,y+325),proc,True)
        c.arrow([(345,y+165),(750,y+165)])
        c.text(545,y+120,request,c.s,True)
        c.arrow([(750,y+240),(345,y+240)])
        c.text(545,y+280,response,c.s,True)
        for j,(store,label,write) in enumerate(stores):
            yy=y+20+j*135
            c.d.line((1760,yy,2175,yy),fill='black',width=5)
            c.d.line((1760,yy+100,2175,yy+100),fill='black',width=5)
            c.d.line((1760,yy,1760,yy+100),fill='black',width=5)
            c.text(1965,yy+50,store,c.s,True)
            py=y+105+j*95 if len(stores)==3 else y+140+j*120
            sy=yy+50
            pts=[(1280,py),(1760,sy)] if write else [(1760,sy),(1280,py)]
            c.arrow(pts)
            c.text(1520,min(py,sy)-45,label,c.s,True)
    return c.save('dfd2')

def er_academic():
    c=Canvas(2200,1470)
    def entity(x,y,w,title,fields):
        h=75+len(fields)*58
        c.d.rectangle((x,y,x+w,y+h),outline='black',width=5)
        c.d.line((x,y+75,x+w,y+75),fill='black',width=4)
        c.text(x+w/2,y+38,title,c.b,True)
        for j,f in enumerate(fields): c.text(x+20,y+82+j*58,f,c.s)
        return h
    entity(30,70,570,'User',['PK  id','email','role'])
    entity(800,70,600,'Student',['PK  id','FK  userId','FK  departmentId','studentCode','semester / section'])
    entity(1600,70,570,'Department',['PK  id','name','code'])
    entity(30,920,570,'Teacher',['PK  id','FK  userId','FK  departmentId'])
    entity(30,500,570,'TeacherSubject',['PK  id','FK  teacherId','FK  subjectId','section'])
    entity(800,920,600,'StudentSubjectEnrollment',['PK  id','FK  studentId','FK  subjectId','active'])
    entity(1600,920,570,'Subject',['PK  id','FK  departmentId','code / semester'])
    c.arrow([(600,180),(800,180)])
    c.text(700,135,'1 : 0..1',c.s,True)
    c.arrow([(1600,300),(1400,300)])
    c.text(1500,255,'1 : N',c.s,True)
    c.arrow([(1100,435),(1100,920)])
    c.text(1190,665,'1 : N',c.s,True)
    c.arrow([(1600,1030),(1400,1030)])
    c.text(1500,985,'1 : N',c.s,True)
    c.arrow([(550,318),(650,318),(650,1040),(600,1040)])
    c.text(710,475,'1 : 0..1',c.s,True)
    c.arrow([(300,920),(300,807)])
    c.text(390,860,'1 : N',c.s,True)
    c.arrow([(1880,1167),(1880,1310),(700,1310),(700,710),(600,710)])
    c.text(1500,1280,'1 : N',c.s,True)
    c.text(1050,1370,'Selected academic relationships',c.s,True)
    return c.save('er_academic')

def er_attendance():
    c=Canvas(2200,1520)
    def entity(x,y,w,title,fields):
        h=70+len(fields)*54
        c.d.rectangle((x,y,x+w,y+h),outline='black',width=5)
        c.d.line((x,y+70,x+w,y+70),fill='black',width=4)
        c.text(x+w/2,y+35,title,c.b,True)
        for j,f in enumerate(fields): c.text(x+16,y+76+j*54,f,c.s)
        return h
    entity(20,45,620,'Student',['PK  id','FK  userId','FK  departmentId'])
    entity(800,45,620,'FaceProfile',['PK  id','FK  studentId (unique)','status'])
    entity(1580,45,600,'FaceEmbedding',['PK  id','FK  faceProfileId','vector / quality'])
    entity(20,620,620,'AttendanceSession',['PK  id','FK  subjectId','FK  teacherId','FK  classroomId','status / endTime'])
    entity(800,620,620,'AttendanceRecord',['PK  id','FK  studentId','FK  sessionId','status / flags','unique(student, session)'])
    entity(1580,620,600,'AttendanceCorrection',['PK  id','FK  attendanceId','original / new status','reason'])
    entity(800,1180,620,'VerificationSession*',['PK  id','FK  studentId / sessionId','flags / expiresAt'])
    c.arrow([(640,155),(800,155)]); c.text(720,110,'1 : 0..1',c.s,True)
    c.arrow([(1420,155),(1580,155)]); c.text(1500,110,'1 : N',c.s,True)
    c.arrow([(330,277),(330,470),(950,470),(950,620)]); c.text(610,425,'1 : N',c.s,True)
    c.arrow([(640,745),(800,745)]); c.text(720,700,'1 : N',c.s,True)
    c.arrow([(1420,745),(1580,745)]); c.text(1500,700,'1 : 0..1',c.s,True)
    c.arrow([(500,960),(500,1110),(940,1110),(940,1180)])
    c.text(700,1065,'1 : N',c.s,True)
    c.text(1670,1300,'* AttendanceVerificationSession',c.s,True)
    return c.save('er_attendance')

def make(name):
    return {'dfd0':context,'dfd1':level1,'dfd2':level2,'er_academic':er_academic,
            'er_attendance':er_attendance}[name]()
