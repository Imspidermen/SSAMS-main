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
    c = Canvas(2200, 1120)
    c.text(1100, 55, 'LEVEL 0 DATA FLOW DIAGRAM - SSAMS', c.b, True)
    c.d.ellipse((835, 290, 1365, 820), outline='black', width=5)
    c.text(1100, 555, '0\nSmart Student\nAttendance System', c.b, True)
    c.rect((45, 210, 410, 390), 'E1\nAdministrator')
    c.rect((45, 730, 410, 910), 'E2\nTeacher')
    c.rect((1780, 465, 2155, 645), 'E3\nStudent')
    c.arrow([(410, 255), (960, 255), (960, 330)])
    c.text(665, 220, 'Academic / policy data', c.s, True)
    c.arrow([(847, 480), (490, 480), (490, 345), (410, 345)])
    c.text(655, 526, 'Status / reports', c.s, True)
    c.arrow([(410, 775), (960, 775)])
    c.text(635, 735, 'Session settings', c.s, True)
    c.arrow([(1030, 812), (1030, 870), (410, 870)])
    c.text(645, 913, 'Roster / status', c.s, True)
    c.arrow([(1780, 513), (1430, 513), (1430, 470), (1352, 470)])
    c.text(1590, 463, 'Location / images', c.s, True)
    c.arrow([(1361, 600), (1780, 600)])
    c.text(1570, 648, 'Mark result / history', c.s, True)
    c.text(1100, 1040, 'All roles also exchange credentials and authentication status with SSAMS.', c.s, True)
    return c.save('dfd0')


def level1():
    c = Canvas(2200, 1780)
    c.text(1100, 55, 'LEVEL 1 DATA FLOW DIAGRAM - SSAMS', c.b, True)
    rows = [
        ('E1-E3\nAll roles', '1.0  Authenticate\nand authorize', 'D1  Users / tokens',
         'Credentials', 'Token / auth status', 'Refresh-token state', 'Account / token data'),
        ('E1\nAdministrator', '2.0  Maintain academics\nand policy', 'D2  Academics / policy',
         'Academic / policy data', 'Updated configuration', 'Academic changes', 'Profiles / assignments'),
        ('E2\nTeacher', '3.0  Manage\nclass sessions', 'D3  Sessions',
         'Session settings', 'Session / roster status', 'Session changes', 'Session state'),
        ('E3\nStudent', '4.0  Enroll, verify\nand mark attendance', 'D4  Face / attempts',
         'Location / images', 'Enrollment / mark result', 'Profiles / attempts', 'References / flags'),
        ('E1-E3\nAll roles', '5.0  Retrieve\nreports / history', 'D5  Records / audit',
         'Report filters', 'Reports / history', None, 'Attendance records')
    ]
    for i, (actor, proc, store, req, res, write, read) in enumerate(rows):
        y = 130 + i * 315
        c.rect((25, y + 40, 350, y + 195), actor)
        c.rect((765, y + 15, 1390, y + 225), proc, True)
        c.d.line((1780, y + 38, 2170, y + 38), fill='black', width=5)
        c.d.line((1780, y + 200, 2170, y + 200), fill='black', width=5)
        c.text(1975, y + 119, store, c.b, True)
        c.arrow([(350, y + 83), (765, y + 83)])
        c.text(558, y + 48, req, c.s, True)
        c.arrow([(765, y + 150), (350, y + 150)])
        c.text(558, y + 184, res, c.s, True)
        if write:
            c.arrow([(1390, y + 83), (1780, y + 83)])
            c.text(1585, y + 45, write, c.s, True)
        c.arrow([(1780, y + 150), (1390, y + 150)])
        c.text(1585, y + 185, read, c.s, True)
    c.arrow([(1910, 960), (1910, 1040), (1310, 1040), (1310, 1090)])
    c.text(1620, 1007, 'Active session', c.s, True)
    c.arrow([(1270, 1300), (1270, 1340), (1980, 1340), (1980, 1428)])
    c.text(1640, 1374, 'Attendance / audit entries', c.s, True)
    c.text(1100, 1730, 'Repeated role identifiers refer to the same external actors.', c.s, True)
    return c.save('dfd1')


def level2():
    c=Canvas(2200,1900)
    c.text(1100, 54, 'LEVEL 2 DATA FLOW DIAGRAM - ATTENDANCE VERIFICATION', c.b, True)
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
        y=112+i*440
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
            c.text(1965,yy+50,store,c.s,True)
            py=y+105+j*95 if len(stores)==3 else y+140+j*120
            sy=yy+50
            elbow = (1520, py)
            path = [(1280, py), elbow, (1520, sy), (1760, sy)]
            path = [point for index, point in enumerate(path) if not index or path[index-1] != point]
            c.arrow(path if write else path[::-1])
            c.text(1520,min(py,sy)-42,label,c.s,True)
    return c.save('dfd2')

def chen_diagram(name, title, entities, links):
    c = Canvas(2200, 1510)
    c.text(1100, 52, title, c.b, True)
    for (first, second, cx, cy, verb, first_count, second_count) in links:
        x1, y1, _, _ = entities[first]
        x2, y2, _, _ = entities[second]
        for x, y, count in ((x1, y1, first_count), (x2, y2, second_count)):
            c.d.line((x, y, cx, cy), fill='black', width=5)
            label_x = (x + cx) / 2 + (40 if cy != y else 0)
            label_y = (y + cy) / 2 - (34 if cx != x else 0)
            c.text(label_x, label_y, count, c.s, True)
        diamond = [(cx - 135, cy), (cx, cy - 62), (cx + 135, cy), (cx, cy + 62)]
        c.d.polygon(diamond, fill='white')
        c.d.line(diamond + [diamond[0]], fill='black', width=5)
        c.text(cx, cy, verb, c.s, True)
    for label, (x, y, width, attributes) in entities.items():
        for tx, ty, attribute in attributes:
            c.d.line((x, y, tx, ty), fill='black', width=5)
            ellipse = (tx - 140, ty - 45, tx + 140, ty + 45)
            c.d.ellipse(ellipse, fill='white', outline='black', width=5)
            c.text(tx, ty, attribute, c.s, True)
        box = (x - width / 2, y - 55, x + width / 2, y + 55)
        c.d.rectangle(box, fill='white')
        c.rect(box, label)
    c.text(1100, 1460, 'Selected relationships and attributes from the Prisma schema. PK = primary key.', c.s, True)
    return c.save(name)


def er_academic():
    entities = {
        'Student': (265, 400, 290, [(150, 225, 'id (PK)'), (470, 185, 'studentCode')]),
        'StudentSubjectEnrollment': (1100, 400, 540, [(955, 180, 'id (PK)'), (1265, 180, 'active')]),
        'Subject': (1920, 400, 290, [(1720, 225, 'id (PK)'), (2055, 180, 'code')]),
        'Teacher': (265, 1110, 290, [(150, 1310, 'id (PK)'), (470, 1310, 'employeeCode')]),
        'TeacherSubject': (1100, 1110, 400, [(955, 1310, 'id (PK)'), (1255, 1310, 'section')]),
        'Department': (1920, 1110, 310, [(1920, 1310, 'id (PK)')]),
    }
    links = [
        ('Student','StudentSubjectEnrollment',650,400,'has','1','N'),
        ('Subject','StudentSubjectEnrollment',1550,400,'receives','1','N'),
        ('Teacher','TeacherSubject',665,1110,'has','1','N'),
        ('Subject','TeacherSubject',1570,790,'assigned','1','N'),
        ('Subject','Department',1920,755,'belongs to','N','1'),
    ]
    return chen_diagram('er_academic', 'ENTITY-RELATIONSHIP DIAGRAM - ACADEMIC ENROLLMENT', entities, links)


def er_attendance():
    entities = {
        'Student': (250, 420, 310, [(165, 215, 'id (PK)')]),
        'FaceProfile': (1100, 420, 360, [(950, 190, 'id (PK)'), (1240, 190, 'status')]),
        'FaceEmbedding': (1940, 420, 375, [(1800, 190, 'id (PK)'), (2050, 290, 'vector')]),
        'AttendanceRecord': (250, 1010, 480, [(160, 1190, 'id (PK)'), (430, 1280, 'status')]),
        'AttendanceSession': (1100, 1010, 470, [(1140, 1240, 'endTime')]),
        'VerificationSession*': (1940, 1010, 460, [(1790, 1240, 'id (PK)'), (2050, 1320, 'expiresAt')]),
    }
    links = [
        ('Student','FaceProfile',660,420,'enrolls','1','0..1'),
        ('FaceProfile','FaceEmbedding',1515,420,'stores','1','N'),
        ('Student','AttendanceRecord',250,710,'earns','1','N'),
        ('AttendanceSession','AttendanceRecord',665,1010,'contains','1','N'),
        ('AttendanceSession','VerificationSession*',1510,1010,'tracks','1','N'),
        ('Student','VerificationSession*',1130,715,'starts','1','N'),
    ]
    return chen_diagram('er_attendance', 'ENTITY-RELATIONSHIP DIAGRAM - ATTENDANCE AND BIOMETRICS', entities, links)


def sequence():
    c = Canvas(2200, 1490)
    c.text(1100, 55, 'UML SEQUENCE DIAGRAM - ATTENDANCE VERIFICATION', c.b, True)
    positions = (235, 790, 1350, 1935)
    for x, name in zip(positions, ('Student browser', 'Application API', 'Vision service', 'PostgreSQL')):
        c.rect((x - 205, 115, x + 205, 205), name)
        for y in range(210, 1440, 30):
            c.d.line((x, y, x, y + 17), fill='black', width=4)

    def message(y, source, target, label, reply=False):
        x1, x2 = positions[source], positions[target]
        if reply:
            for x in range(min(x1, x2) + 12, max(x1, x2) - 18, 30):
                c.d.line((x, y, x + 17, y), fill='black', width=5)
            direction = 1 if x2 > x1 else -1
            c.arrow([(x2 - 30 * direction, y), (x2, y)])
        else:
            c.arrow([(x1, y), (x2, y)])
        c.text((x1 + x2) / 2, y - 34, label, c.s, True)

    message(295, 0, 1, 'Submit location')
    message(375, 1, 3, 'Validate and create attempt')
    message(455, 1, 0, 'Attempt ID', True)
    message(535, 0, 1, 'Submit face image')
    message(615, 1, 2, 'Compare face')
    message(695, 2, 1, 'Match result', True)
    message(775, 1, 0, 'Verification status', True)
    c.d.rectangle((35, 817, 1580, 1135), outline='black', width=4)
    c.text(55, 827, 'opt [motion checks required]', c.b)
    message(940, 0, 1, 'Submit frame burst')
    message(1015, 1, 2, 'Analyze motion')
    message(1090, 2, 1, 'Challenge result', True)
    message(1215, 0, 1, 'Request attendance mark')
    message(1295, 1, 3, 'Check attempt and commit record')
    message(1375, 1, 0, 'Mark result', True)
    return c.save('sequence')


def classes():
    c = Canvas(2200, 1110)
    c.text(1100, 55, 'UML CLASS DIAGRAM - LOGICAL SERVICE RESPONSIBILITIES', c.b, True)
    def compartment(x, y, title, lines):
        c.d.rectangle((x, y, x + 590, y + 270), outline='black', width=5)
        c.d.line((x, y + 76, x + 590, y + 76), fill='black', width=4)
        c.text(x + 295, y + 38, title, c.b, True)
        for i, line in enumerate(lines):
            c.text(x + 18, y + 96 + i * 51, line, c.s)
    compartment(20, 145, 'Session service', ['Start and end owned sessions', 'Assemble live rosters'])
    compartment(800, 145, 'Verification service', ['Check location and eligibility', 'Track challenges', 'Commit attendance marks'])
    compartment(1580, 145, 'Face service', ['Manage face enrollment', 'Compare face references'])
    compartment(800, 700, 'Vision API client', ['Send images or frames', 'Return analysis results'])
    compartment(1580, 700, 'Vision service', ['Extract face embeddings', 'Analyze head turns and blinks'])
    c.arrow([(1390, 290), (1580, 290)])
    c.arrow([(1100, 415), (1100, 700)])
    c.arrow([(1875, 415), (1875, 513), (1290, 513), (1290, 700)])
    c.arrow([(1390, 820), (1580, 820)])
    c.text(1100, 1045, 'Boxes represent responsibilities of implementation modules.', c.s, True)
    return c.save('classes')


def make(name):
    return {'dfd0':context,'dfd1':level1,'dfd2':level2,'er_academic':er_academic,
            'er_attendance':er_attendance,'sequence':sequence,'classes':classes}[name]()
