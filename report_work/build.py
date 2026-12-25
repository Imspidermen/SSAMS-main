from pathlib import Path
import re
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import diagrams

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'output'
OUT.mkdir(exist_ok=True)
FONT = 'Times New Roman'

def parse(path):
    chapters = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('# '):
            chapters.append([line[2:], []])
        elif line.startswith('## '):
            chapters[-1][1].append([line[3:], []])
        elif line.strip():
            chapters[-1][1][-1][1].append(line)
    return chapters

chapters = parse(ROOT/'content.txt')
extras = parse(ROOT/'extra.txt')
for i, (_, sections) in enumerate(chapters):
    sections.insert(len(sections) if i in (2,3) else max(1, len(sections)-1), extras[i][1][0])
details=parse(ROOT/'detail.txt')
details+=parse(ROOT/'deeper.txt')
for title,sections in details:
    target=next(s for t,s in chapters if t==title)
    target.insert(len(target) if title in ('System Design','System Analysis and Requirements') else len(target)-1,sections[0])

# Update the design chapter in place in the source outline.
design=next(s for t,s in chapters if t=='System Design')
for heading,lines in design:
    for j,line in enumerate(lines):
        if line.startswith('@FIG flow'):
            lines[j:j+1]=[
                '@FIG dfd0',
                'Figure 4.3 decomposes the system into authentication, academic management, session management, verification and reporting. The data stores represent logical groups of PostgreSQL tables. Repeated user symbols represent the same role-bearing accounts.',
                '@FIG dfd1',
                'The Level 1 view shows principal flows. Verification also reads enrollment and session state from the academic and session stores. The verification process calls the internal vision service for face and motion analysis. Successful marking writes the attendance record and produces audit and notification entries.']
            break
    for j,line in enumerate(lines):
        if line=='@FIG er':
            lines[j:j+1]=[
                '@FIG er_academic',
                'In Figure 4.6, rectangles represent entity types, diamonds represent relationships, and ovals show selected attributes. PK identifies a primary key. The labels 1, 0..1 and N denote one, zero or one, and many respectively. Student and teacher subject links are represented by separate junction entities. The view omits courses and other supporting tables for clarity.',
                'Figure 4.7 shows selected attendance and biometric relationships. A student may have one face profile with multiple embeddings. A session may have many records and verification attempts. The student also owns attendance records and verification attempts. VerificationSession in the figure denotes AttendanceVerificationSession. The schema separately allows up to one correction per attendance record.',
                '@FIG er_attendance']
            break
    for j,line in enumerate(lines):
        if line.startswith('@FIG '): continue
        line=line.replace('Figure 4.3 presents the principal role interactions','Figure 4.4 presents the principal role interactions')
        line=line.replace('Figure 4.4 shows the sequence','Figure 4.5 shows the sequence')
        line=line.replace('Figure 4.5 shows a selected entity relationship view','Figure 4.6 shows selected academic entity relationships')
        line=line.replace('Figure 4.6 presents a logical class view','Figure 4.8 presents a logical class view')
        line=line.replace('Figure 4.7 is a schematic','Figure 4.9 is a schematic')
        if line.startswith('Figure 4.2 outlines'):
            line='Figure 4.2 presents the Level 0 context DFD. Administrators submit academic and policy data, teachers submit session settings, and students submit location and camera inputs. The system returns status, rosters, reports or marking results to the relevant role.'
        if line.startswith('The browser sends a face image'):
            line='The browser sends a face image and, when requested, bursts of frames to the application API. The API forwards the relevant data to the vision service and updates the attempt with the results. The final request supplies the verification identifier. The API checks the attempt and creates the attendance record within a database transaction.'
        lines[j]=line

# Insert a Level 2 decomposition of the marking branch of process 4.0.
for heading,lines in design:
    for j,line in enumerate(lines):
        if not line.startswith('@FIG '):
            lines[j]=re.sub(r'Figure 4\.(\d+)',lambda m:
                'Figure 4.'+str(int(m.group(1))+1) if 4<=int(m.group(1))<=9 else m.group(0),line)
    if '@FIG dfd1' in lines:
        pos=lines.index('@FIG dfd1')+1
        lines[pos:pos]=[
            'Figure 4.4 expands the attendance-marking branch of process 4.0. The four subprocesses exchange data through the stored verification attempt. Face enrollment is a separate operation and is outside this decomposition.',
            '@FIG dfd2',
            'Subprocess 4.1 checks the active session, enrollment and location, then creates an attempt. Subprocess 4.2 compares the submitted face with the enrolled references. Subprocess 4.3 records head-movement and blink results when required. Subprocess 4.4 checks the stored flags and active session before creating the attendance record. The application calls the internal vision service for image analysis. Repeated store symbols refer to the same logical stores shown in Figure 4.3.'
        ]

tables = {
 'method': ('Table 2.1', 'Qualitative comparison of attendance methods',
  ['Method','Identity signal','Location signal','Main limitation'],
  [['Paper register','Teacher observation','Classroom context','Manual aggregation'],
   ['Shared code','Code possession','Depends on setup','Code can be shared'],
   ['Card reader','Card possession','Reader location','Card can be transferred'],
   ['SSAMS','Face comparison','Browser geofence','Device and input limitations']]),
 'requirements': ('Table 3.1', 'Runtime requirements',
  ['Component','Requirement','Purpose'],
  [['Browser','Camera and location access','Capture verification inputs'],
   ['Application','Node.js 18.18+ and npm 9+','Build and serve web application'],
   ['Vision','Python 3.10+ and dependencies','Local image processing'],
   ['Database','PostgreSQL','Persistent relational records'],
   ['Linux host','OpenGL library if required','OpenCV runtime support']]),
 'trace': ('Table 3.2', 'Selected requirement traceability',
  ['Requirement','Source location','Proposed check'],
  [['Role protection','middleware/auth.ts','Request a restricted route'],
   ['Location check','utils/geo.ts','Test inside and outside radius'],
   ['Face verification','services/attendanceVerificationService.ts','Submit mismatched references'],
   ['Duplicate control','prisma/schema.prisma','Submit concurrent marks']]),
 'dictionary': ('Table 3.3', 'Selected attendance data dictionary',
  ['Entity and field','Meaning','Constraint or use'],
  [['Student.studentCode','Institutional student code','Unique'],
   ['AttendanceSession.endTime','Session closing time','Checked before marking'],
   ['AttendanceRecord.studentId','Student linked to a mark','Unique with sessionId'],
   ['FaceProfile.status','Enrollment state','Controls reference availability'],
   ['AttendanceVerificationSession.expiresAt','Attempt expiration','Checked when loading attempt']]),
 'tests': ('Table 6.1', 'Acceptance test specification',
  ['ID','Scenario','Expected outcome'],
  [['T01','Teacher starts assigned session','Active session created'],
   ['T02','Unassigned teacher starts session','Request denied'],
   ['T03','Student outside geofence','Location rejected'],
   ['T04','Face does not match','Verification rejected'],
   ['T05','All required checks pass','One attendance record'],
   ['T06','Duplicate mark submitted','Conflict or closed attempt'],
   ['T07','Expired verification attempt','Request rejected'],
   ['T08','Teacher corrects another session','Request denied']]),
 'suites': ('Table 6.2', 'Automated test sources',
  ['Layer','Location','Coverage examples'],
  [['Backend','backend/tests','Geofence, tokens, sessions'],
   ['Frontend','frontend/src/**/*.test.*','Routes, forms, error states'],
   ['Vision','ai-service/tests','Images, embeddings, motion']]),
 'execution': ('Table 6.3', 'Executed automated test outcomes',
  ['Suite','Passed','Failed','Observation'],
  [['Backend','30','0','Test configuration supplied'],
   ['Frontend','118','1','Missing alert role in tested state'],
   ['Vision','44','0','Dependency warnings reported']]),
 'outcomes': ('Table 7.1', 'Implemented capabilities and evidence needs',
  ['Capability','Source evidence','Further evaluation'],
  [['Session management','Teacher service and routes','Integrated session test'],
   ['Face comparison','SFace extraction and cosine','Genuine and impostor trials'],
   ['Geofence','Server distance calculation','Indoor device measurements'],
   ['Reporting','Database query and CSV export','Absence policy and scale']])
}

def diagram(key):
    # Each diagram is an original schematic based on the repository.
    im = Image.new('RGB', (1800, 850), 'white')
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype('C:/Windows/Fonts/times.ttf', 39)
    small = ImageFont.truetype('C:/Windows/Fonts/times.ttf', 32)
    def box(x,y,w,h,s):
        bounds = (x, y, x+w, y+h)
        if key == 'architecture':
            d.rounded_rectangle(bounds, radius=20, fill='#f2f2f2', outline='black', width=4)
        else:
            d.rectangle(bounds, outline='black', width=4)
        lines=s.split('\n')
        for j,t in enumerate(lines):
            f=font if len(t)<24 else small
            b=d.textbbox((0,0),t,font=f)
            d.text((x+(w-(b[2]-b[0]))/2,y+(h-len(lines)*46)/2+j*46-4),t,font=f,fill='black')
    def arrow(points):
        d.line(points, fill='black', width=4)
        (x0,y0),(x,y)=points[-2:]
        import math
        a=math.atan2(y-y0,x-x0)
        d.polygon([(x,y),(x-20*math.cos(a-.45),y-20*math.sin(a-.45)),
                   (x-20*math.cos(a+.45),y-20*math.sin(a+.45))],fill='black')
    if key=='architecture':
        box(30,275,360,140,'React browser\nRole portals')
        box(610,275,400,140,'Express API\nAuthorization')
        box(1300,55,460,140,'PostgreSQL\nPrisma access')
        box(1300,490,460,140,'FastAPI vision\nMediaPipe and SFace')
        arrow([(390,345),(610,345)])
        arrow([(1010,310),(1150,310),(1150,125),(1300,125)])
        arrow([(1010,380),(1150,380),(1150,560),(1300,560)])
    elif key=='usecase':
        d.rectangle((500,85,1750,765),outline='black',width=4)
        d.text((900,96),'SSAMS system boundary',font=small,fill='black')
        for y,role,actions in [(180,'Admin',['Manage academics','Configure policy']),
                                (390,'Teacher',['Manage sessions','Review roster']),
                                (600,'Student',['Enroll face','Mark attendance'])]:
            d.ellipse((130,y-45,195,y+20),outline='black',width=4)
            d.line((162,y+20,162,y+80),fill='black',width=4)
            d.line((110,y+40,215,y+40),fill='black',width=4)
            d.line((110,y+115,162,y+80,215,y+115),fill='black',width=4)
            d.text((245,y+20),role,font=font,fill='black')
            d.line((400,y+30,610,y+25),fill='black',width=3)
            d.line([(400,y+30),(470,y+30),(470,y-50),(1415,y-50),(1415,y-30)],fill='black',width=3)
            for j,action in enumerate(actions):
                x=610+j*560
                d.ellipse((x,y-30,x+490,y+80),fill='white',outline='black',width=4)
                b=d.textbbox((0,0),action,font=font)
                d.text((x+(490-b[2])/2,y+3),action,font=font,fill='black')
    elif key=='interface':
        d.rectangle((35,95,1765,775),outline='black',width=4)
        box(55,120,400,85,'Role navigation')
        box(55,235,400,510,'Dashboard\nSessions\nHistory')
        box(490,120,1250,85,'Page header and account controls')
        box(490,235,1250,160,'Session or record overview')
        box(490,425,1250,320,'Main content\nForms, tables or verification steps')
    title = {'architecture': 'SYSTEM ARCHITECTURE - SSAMS',
             'usecase': 'UML USE CASE DIAGRAM - SSAMS',
             'interface': 'ROLE PORTAL LAYOUT - SSAMS'}[key]
    d.text((900, 25), title, font=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf', 41),
           anchor='mt', fill='black')
    path=ROOT/(key+'.png')
    im.save(path,dpi=(300,300))
    return path

def test_chart():
    c = diagrams.Canvas(2200, 900)
    c.text(1100, 55, 'RECORDED AUTOMATED TEST OUTCOMES', c.b, True)
    c.text(1130, 815, 'Number of tests', c.s, True)
    start, scale, axis_y = 455, 10, 710
    c.d.line((start, axis_y, start + 120 * scale, axis_y), fill='black', width=5)
    for tick in range(0, 121, 20):
        x = start + tick * scale
        c.d.line((x, axis_y, x, axis_y + 18), fill='black', width=4)
        c.text(x, axis_y + 55, str(tick), c.s, True)
    for i, (suite, passed, failed, _) in enumerate(tables['execution'][3]):
        y = 185 + i * 175
        c.text(230, y + 42, suite, c.b, True)
        bar_end = start + (int(passed) + int(failed)) * scale
        c.d.rectangle((start, y, bar_end, y + 84), fill='#dedede', outline='black', width=4)
        c.text(1920, y + 42, f'{passed} passed, {failed} failed', c.s, True)
    return c.save('test_outcomes')


figures = {'architecture':'System Architecture',
           'dfd0':'Level 0 Data Flow Diagram of SSAMS',
           'dfd1':'Level 1 Data Flow Diagram of SSAMS',
           'dfd2':'Level 2 Data Flow Diagram of Attendance Verification',
           'usecase':'Role Use Cases','sequence':'Verification Sequence',
           'er_academic':'Academic Entity Relationships',
           'er_attendance':'Attendance and Biometric Entity Relationships',
           'classes':'Logical Class Responsibilities','interface':'Role Portal Layout Schematic'}

doc=Document()
sec=doc.sections[0]
def setup(s):
    s.page_width=Cm(21); s.page_height=Cm(29.7)
    s.left_margin=Cm(3.5); s.right_margin=Cm(2.5)
    s.top_margin=Cm(2.5); s.bottom_margin=Cm(2.5)
    s.footer_distance=Cm(1.25)
setup(sec)
def style_font(st,size,bold=False):
    st.font.name=FONT; st.font.size=Pt(size); st.font.bold=bold
    st.font.color.rgb=RGBColor(0,0,0)
    fonts=st.element.get_or_add_rPr().rFonts
    for attr in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        fonts.attrib.pop(qn('w:'+attr),None)
    for attr in ('ascii','hAnsi','eastAsia','cs'): fonts.set(qn('w:'+attr),FONT)
normal=doc.styles['Normal']; style_font(normal,12)
pf=normal.paragraph_format
pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY; pf.line_spacing=1.5
pf.space_after=Pt(6); pf.space_before=Pt(0)
pf.widow_control=True
for name,size,align in [('Heading 1',16,WD_ALIGN_PARAGRAPH.CENTER),
                        ('Heading 2',14,WD_ALIGN_PARAGRAPH.LEFT),
                        ('Heading 3',12,WD_ALIGN_PARAGRAPH.LEFT)]:
    st=doc.styles[name]; style_font(st,size,True)
    st.paragraph_format.alignment=align
    st.paragraph_format.space_before=Pt(12); st.paragraph_format.space_after=Pt(6)
    st.paragraph_format.keep_with_next=True
    st.paragraph_format.line_spacing=1.0
for name,size,align in [('Front Heading',16,WD_ALIGN_PARAGRAPH.CENTER),
                        ('Figure Caption',11,WD_ALIGN_PARAGRAPH.CENTER),
                        ('Table Caption',11,WD_ALIGN_PARAGRAPH.CENTER),
                        ('Report Table',11,WD_ALIGN_PARAGRAPH.LEFT),
                        ('Reference Text',12,WD_ALIGN_PARAGRAPH.LEFT),
                        ('Report Code',10,WD_ALIGN_PARAGRAPH.LEFT)]:
    st=doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    style_font(st,size,name=='Front Heading')
    st.paragraph_format.alignment=align
    st.paragraph_format.line_spacing=1.0
    st.paragraph_format.space_after=Pt(6)
    if name in ('Front Heading','Table Caption'): st.paragraph_format.keep_with_next=True
doc.styles['Report Code'].font.name='Courier New'
for attr in ('eastAsia', 'cs'):
    doc.styles['Report Code'].element.rPr.rFonts.set(qn('w:' + attr), 'Courier New')
for name in ('Figure Caption','Table Caption'):
    doc.styles[name].paragraph_format.space_before=Pt(6)

def caption(number, title, style):
    p = doc.add_paragraph(style=style)
    p.add_run(number + ':').bold = True
    p.add_run(' ' + title)
    return p
for name in ('TOC 1','TOC 2','TOC 3'):
    if name not in doc.styles: doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    st=doc.styles[name]; style_font(st,12)
    st.paragraph_format.line_spacing=1.0
    st.paragraph_format.space_after=Pt(6)

def field(p,code):
    r=p.add_run(); b=OxmlElement('w:fldChar'); b.set(qn('w:fldCharType'),'begin'); r._r.append(b)
    r=p.add_run(); ins=OxmlElement('w:instrText'); ins.set(qn('xml:space'),'preserve'); ins.text=' '+code+' '; r._r.append(ins)
    r=p.add_run(); e=OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'),'end'); r._r.append(e)
def numbering(s,fmt,start):
    pr=s._sectPr
    el=pr.find(qn('w:pgNumType'))
    if el is None: el=OxmlElement('w:pgNumType'); pr.append(el)
    el.set(qn('w:fmt'),fmt); el.set(qn('w:start'),str(start))
def footer(s):
    p=s.footer.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after=Pt(0)
    field(p,'PAGE')
    for r in p.runs: r.font.name=FONT; r.font.size=Pt(11)
numbering(sec,'lowerRoman',1); footer(sec)
sec.different_first_page_header_footer=True

def cover_line(text, size=13, bold=False, gap=11.4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = Pt(size + 4)
    p.paragraph_format.space_after = Pt(gap)
    # The reference uses a superscript ordinal on the two semester lines.
    before, marker, after = text.partition('{th}')
    r = p.add_run(before)
    r.font.size = Pt(size)
    r.bold = bold
    if marker:
        r = p.add_run('th')
        r.font.size = Pt(size)
        r.font.superscript = True
        p.add_run(after).font.size = Pt(size)
    return p

def front(t):
    p=doc.add_paragraph(t,'Front Heading')
    p.paragraph_format.page_break_before=True
def para(t,style=None): return doc.add_paragraph(t,style)
cover_line('SMART STUDENT ATTENDANCE', 20, True, 10.5)
cover_line('MANAGEMENT SYSTEM', 20, True, 18)
cover_line('A Project Report Submitted')
cover_line('In partial fulfillment of the requirements for the 5{th} Semester of')
cover_line('Bachelor of Computer Applications (BCA)', bold=True, gap=39)
logo = ROOT / 'institute_logo.png'
p = cover_line('', gap=31)
p.paragraph_format.line_spacing = 1.0
p.add_run().add_picture(str(logo), width=Pt(158))
cover_line('Submitted by:', bold=True)
cover_line('Ashadeep Hazarika')
cover_line('Roll No. 1    •    Enrolment No. 2433154721')
cover_line('BCA 5{th} Semester (BCA)')
cover_line('Under the guidance of')
cover_line('Mrs. Emi Kalita, Assistant Professor', gap=39.8)
cover_line('Department of Computer Science')
cover_line('Debraj Roy College, Golaghat - 785621')
cover_line('(Affiliated to Dibrugarh University)')
cover_line('Academic session 2026–27     •     December 2026', gap=0)
front('CERTIFICATE')
para('This is to certify that the project report entitled “Smart Student Attendance Management System” submitted by Ashadeep Hazarika, Roll No. 1, Enrolment No. 2433154721, in partial fulfillment of the requirements for the award of the degree of Bachelor of Computer Applications (BCA) at Debraj Roy College, affiliated to Dibrugarh University, is a record of bona fide work carried out under my supervision and guidance during the academic session 2026–27.')
para('The work embodied in this report has not been submitted elsewhere for the award of any other degree or diploma.')
para('Place: Golaghat                         Date: __________________')
for t in ['Mrs. Emi Kalita\nAssistant Professor, Project Guide\nSignature: ____________________',
          'Mr. Jinku Borkotoky\nHead of Department\nSignature: ____________________',
          'External Examiner: ____________________']:
    p=para(t)
    p.paragraph_format.space_before=Pt(44)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_together=True
front('DECLARATION')
para('I, Ashadeep Hazarika, hereby declare that the project report entitled “Smart Student Attendance Management System”, submitted to Debraj Roy College in partial fulfillment of the requirements for the degree of Bachelor of Computer Applications (BCA), is a record of original work done by me under the guidance of Mrs. Emi Kalita.')
para('This report has not been submitted, in part or in full, to any other university or institution for the award of any degree, diploma or certificate. All sources of information, ideas and software used have been duly acknowledged and cited in the references.')
para('Place: Golaghat                         Date: __________________')
p = para('Signature: ____________________\nAshadeep Hazarika\nRoll No. 1, Enrolment No. 2433154721')
p.paragraph_format.space_before = Pt(44)
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
p.paragraph_format.keep_together = True
front('ACKNOWLEDGMENT')
para('I thank Mrs. Emi Kalita, Assistant Professor in the Department of Computer Science at Debraj Roy College, for her guidance in defining the project scope and refining the technical approach.')
para('I thank Mr. Jinku Borkotoky, Head of the Department of Computer Science, and the faculty members for their academic support. I also thank Dr. Jayanta Barukial, Principal of Debraj Roy College, for supporting the academic environment in which I carried out the project.')
para('I appreciate the work of the developers and maintainers of the open-source tools used in this project. I also thank my classmates, friends and family for their encouragement.')
para('Ashadeep Hazarika\nDate: __________________').alignment = WD_ALIGN_PARAGRAPH.LEFT
front('ABSTRACT')
p=para('Manual attendance registers require repeated consolidation and can be difficult to audit. A digital submission alone may also leave uncertainty about whether the student is present in the classroom. The Smart Student Attendance Management System addresses these problems through a role-based web application that connects academic records with a time-limited verification workflow. Administrators maintain academic information and policy, teachers open and review sessions, and students enroll a face profile and mark attendance for eligible classes. The application uses a React and TypeScript interface, a Node.js and Express application programming interface, a PostgreSQL database and a separate Python computer-vision service. The server checks class eligibility and a classroom geofence before comparing a captured face with enrolled numerical references. Optional head-movement and blink checks analyse short frame sequences. A server-tracked verification attempt and a database uniqueness constraint support controlled recording. The system also provides roster review, corrections, notifications and report export. Automated component tests were executed in the available environment. Backend and vision suites passed, while one frontend accessibility assertion failed. These results support selected implementation paths and do not establish classroom recognition accuracy or production capacity. A supervised pilot is needed to measure error rates, completion time and usability. Privacy controls, accessible alternatives and deployment hardening remain important before institutional use.')
p.paragraph_format.line_spacing=1.0
para('Keywords: attendance management, face verification, geofencing, liveness, student records','Reference Text')
front('TABLE OF CONTENTS')
para('[[TOC]]')
front('LIST OF FIGURES'); para('[[FIGLIST]]')
front('LIST OF TABLES'); para('[[TABLIST]]')
front('LIST OF ABBREVIATIONS')
abbreviations = [
    ('API', 'Application Programming Interface'), ('CSV', 'Comma-Separated Values'),
    ('CV', 'Computer Vision'), ('DFD', 'Data Flow Diagram'), ('EAR', 'Eye Aspect Ratio'),
    ('ER', 'Entity–Relationship'), ('FK', 'Foreign Key'), ('GPS', 'Global Positioning System'),
    ('HTTP', 'Hypertext Transfer Protocol'), ('JWT', 'JSON Web Token'),
    ('PK', 'Primary Key'), ('SFace', 'Sigmoid-Constrained Hypersphere Face Recognition'),
    ('SQL', 'Structured Query Language'), ('SRS', 'Software Requirements Specification'),
    ('SSAMS', 'Smart Student Attendance Management System'), ('UI', 'User Interface'),
    ('UML', 'Unified Modeling Language')
]
def add_table(key):
    number,title,heads,rows=tables[key]
    caption(number, title, 'Table Caption')
    add_grid(heads, rows)

def add_grid(heads, rows):
    table=doc.add_table(rows=1,cols=len(heads))
    table.style='Table Grid'; table.autofit=False
    table.alignment=WD_TABLE_ALIGNMENT.CENTER
    width=Cm(15)
    for col in table.columns: col.width=int(width/len(heads))
    for i,h in enumerate(heads):
        cell=table.rows[0].cells[i]; cell.text=h
        for p in cell.paragraphs:
            p.style='Report Table'
            for r in p.runs: r.bold=True
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    for row in rows:
        cells=table.add_row().cells
        for cell,value in zip(cells,row):
            cell.text=value
            for p in cell.paragraphs: p.style='Report Table'
        trpr=table.rows[-1]._tr.get_or_add_trPr()
        trpr.append(OxmlElement('w:cantSplit'))
    for row in table.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next=True


add_grid(('Abbreviation', 'Meaning'), abbreviations)
main=doc.add_section(WD_SECTION.NEW_PAGE); setup(main)
main.different_first_page_header_footer=False
main.footer.is_linked_to_previous=False
numbering(main,'decimal',1); footer(main)

summaries=[
 'The chapter established the attendance problem, the project objectives and the boundaries of the proposed workflow.',
 'The reviewed methods motivate combining identity, location and motion signals while evaluating each signal’s limitations.',
 'The requirements connect role permissions, academic eligibility and verification to observable acceptance conditions.',
 'The design separates browser interaction, application decisions, vision processing and persistent records.',
 'The implementation connects the role portals to protected services and a server-tracked verification process.',
 'The test evidence covers component behavior and identifies an unresolved frontend assertion. Integrated and field testing remain necessary.',
 'The implemented outputs support a supervised pilot, while accuracy, capacity and operational impact remain unmeasured.',
 'The next phase should focus on accessibility, reporting rules, privacy controls and a documented pilot.'
]
introductions = [
    'This chapter describes the attendance problem, the project objectives and the academic activities covered by the proposed system.',
    'This chapter compares established attendance approaches and reviews the computer-vision methods that informed the verification workflow.',
    'This chapter defines system actors, functional requirements, operating constraints and criteria for evaluating the implemented behavior.',
    'This chapter presents the system boundary, data flows, interaction models and database relationships that support classroom attendance.',
    'This chapter explains how the browser, application server, database and vision service implement the attendance workflow.',
    'This chapter describes the test strategy, recorded component-test outcomes and remaining integrated evaluation work.',
    'This chapter examines the implemented outputs, their use in attendance administration and the limits of the available evidence.',
    'This chapter summarizes the work and identifies the changes and evaluation needed before institutional adoption.',
]
citation_order = {}
for ci,(title,sections) in enumerate(chapters,1):
    p=doc.add_paragraph('CHAPTER '+str(ci)+'  '+title.upper(),'Heading 1')
    if ci>1: p.paragraph_format.page_break_before=True
    para(introductions[ci-1])
    for si,(st,lines) in enumerate(sections,1):
        doc.add_paragraph(f'{ci}.{si}  {st}','Heading 2')
        for line in lines:
            if line.startswith('@TABLE '):
                add_table(line.split()[1]); continue
            if line == '@CHART test_outcomes':
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                p.add_run().add_picture(str(test_chart()), width=Cm(15))
                caption('Figure 7.1', 'Recorded Automated Test Outcomes by Suite', 'Figure Caption')
                continue
            if line.startswith('@FIG '):
                key=line.split()[1]
                index=list(figures).index(key)+1
                p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next=True
                img=diagrams.make(key) if key in ('dfd0','dfd1','dfd2','er_academic','er_attendance','sequence','classes') else diagram(key)
                p.add_run().add_picture(str(img),width=Cm(15))
                caption(f'Figure 4.{index}', figures[key], 'Figure Caption')
                continue
            if line.startswith('@EQ '):
                p=para('', 'Reference Text')
                p.paragraph_format.tab_stops.add_tab_stop(Cm(7.5), WD_TAB_ALIGNMENT.CENTER)
                p.paragraph_format.tab_stops.add_tab_stop(Cm(15), WD_TAB_ALIGNMENT.RIGHT)
                p.add_run('\tcos(x, y) = (x · y) / (||x|| ||y||)\t(5.1)')
                continue
            if line.startswith('@CODE '):
                para('return float(np.clip(np.dot(va, vb) / denom, -1.0, 1.0))','Report Code')
                continue
            # Shift research references after the repository citation.
            line=re.sub(r'\[(\d+)\]',lambda m:'['+str(int(m.group(1))+1)+']',line)
            if ci==1 and st=='Background and Context' and line.startswith('The Smart Student'):
                line=line.replace('System (SSAMS)','System (SSAMS) [1]')
            if ci==3 and st=='Hardware and Software Requirements' and line.startswith('For a local'):
                line=line.replace('secure context or supported local development context','secure context or supported local development context [8]')
            if ci==4 and st=='Database Design' and line.startswith('The Prisma schema'):
                line=line.replace('defines relations','defines relations').replace('frequently queried fields.','frequently queried fields. PostgreSQL enforces unique constraints on the relevant column combinations [9].')
            line = re.sub(r'\[(\d+)\]', lambda m:
                          f'[{citation_order.setdefault(int(m.group(1)), len(citation_order) + 1)}]', line)
            para(line)
    doc.add_paragraph(f'{ci}.{len(sections)+1}  Chapter Summary', 'Heading 2')
    para(summaries[ci-1])

refs=[
 'SSAMS project, “Smart Student Attendance Management System,” repository README, source modules and Prisma schema, local project files.',
 'F. Schroff, D. Kalenichenko, and J. Philbin, “FaceNet: A unified embedding for face recognition and clustering,” in Proc. IEEE Conf. Computer Vision and Pattern Recognition, 2015. [Online]. Available: https://arxiv.org/abs/1503.03832',
 'OpenCV, “DNN-based face detection and recognition,” OpenCV documentation. [Online]. Available: https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html',
 'Y. Kartynnik, A. Ablavatski, I. Grishchenko, and A. Grundmann, “Real-time facial surface geometry from monocular video on mobile GPUs,” 2019. [Online]. Available: https://arxiv.org/abs/1907.06724',
 'C. Lugaresi et al., “MediaPipe: A framework for building perception pipelines,” 2019. [Online]. Available: https://arxiv.org/abs/1906.08172',
 'T. Soukupová and J. Čech, “Real-time eye blink detection using facial landmarks,” in Proc. 21st Computer Vision Winter Workshop, 2016. [Online]. Available: https://cmp.felk.cvut.cz/ftp/articles/cech/Soukupova-CVWW-2016.pdf',
 'Y. Zhong et al., “SFace: Sigmoid-constrained hypersphere loss for robust face recognition,” IEEE Trans. Image Processing, vol. 30, pp. 2587–2598, 2021, doi: 10.1109/TIP.2020.3048632.',
 'MDN Web Docs, “Geolocation: getCurrentPosition() method.” [Online]. Available: https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/getCurrentPosition',
 'PostgreSQL Global Development Group, “Constraints,” PostgreSQL documentation. [Online]. Available: https://www.postgresql.org/docs/current/ddl-constraints.html'
]
p=doc.add_paragraph('REFERENCES','Heading 1'); p.paragraph_format.page_break_before=True
for original, number in citation_order.items():
    para(f'[{number}] {refs[original-1]}','Reference Text')
appendices=[
 ('APPENDIX A  LOCAL SETUP',[
  ('Prerequisites','Install the Node.js and Python versions documented in the repository, and provide a PostgreSQL database. Review README.md and START.md for operating-system-specific instructions. Use an isolated test database for evaluation.'),
  ('Configuration','Set DATABASE_URL and strong JWT access and refresh secrets in the backend environment. Configure the allowed origin and AI_SERVICE_URL. Keep secrets out of source control. The example container credentials must be replaced before deployment.'),
  ('Startup','The repository documents npm start for production-style startup and npm run dev for development. The launcher can open a public tunnel. Review START.md and disable public exposure when it is unnecessary. Docker Compose provides a separate optional deployment path.'),
  ('Verification','Check the API health endpoint and vision health endpoint. Confirm that database migrations have been applied. Use test accounts for each role and verify the session workflow before entering real student information.')]),
 ('APPENDIX B  EVALUATION WORKSHEET',[
  ('Environment','Record the date, tester, application revision, operating system, browser, device, camera, network and classroom location. Record the configuration of the match threshold, radius and required challenges. Obtain the appropriate consent before collecting biometric data.'),
  ('Trial record','For each trial, record an anonymous participant code, genuine or impostor comparison, lighting condition, similarity score, decision, retry count and elapsed time. Keep identifying information separate from the worksheet. Do not include raw images or embeddings in the report.'),
  ('Summary','Calculate false acceptance and false rejection using the relevant attempt counts. Record the number of participants and trials, along with exclusions and failure reasons. Report median and tail completion times with the sample size and conditions.'),
  ('Review','Record any accessibility barriers, location failures and manual interventions. Compare the pilot with the existing attendance process under comparable conditions. Obtain institutional review before changing policy or deploying the system.')]),
 ('APPENDIX C  SELECTED API OPERATIONS',[
  ('Session operations','POST /api/attendance/sessions starts a teacher session. POST /api/attendance/sessions/:id/stop ends an owned session. GET /api/attendance/sessions/:id/live returns the teacher’s roster view.'),
  ('Verification operations','POST /api/attendance/location-check creates an attempt. POST /api/attendance/face/verify compares a face. POST /api/attendance/liveness and POST /api/attendance/blink analyse frame bursts. POST /api/attendance/mark requests the final record.'),
  ('Profile and reports','POST /api/face/enroll submits enrollment samples. GET /api/face/status returns enrollment status. POST /api/face/reset/:studentId is restricted to administrators. GET /api/reports/attendance provides an authorised attendance report.'),
  ('Operational note','Protected operations require authentication and the appropriate role. Request bodies and response details are defined in the route validators and frontend API contract. Use the contract and source as the authority when implementing a client.')])
]
for title,items in appendices:
    p=doc.add_paragraph(title,'Heading 1'); p.paragraph_format.page_break_before=True
    for h,t in items:
        doc.add_paragraph(h,'Heading 2'); para(t)
doc.save(OUT/'SSAMS_Project_Report.docx')
