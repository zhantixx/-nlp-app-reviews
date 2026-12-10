from pathlib import Path
from io import BytesIO
from html import escape
from docx import Document
from docx.text.paragraph import Paragraph as DParagraph
from docx.table import Table as DTable
from docx.oxml.ns import qn
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
root=Path.cwd();source=root/'reports/Әуелхан Жанат NLP есебі 19 бет.docx';d=Document(source)
for name,file in [('TNR','times.ttf'),('TNR-Bold','timesbd.ttf'),('TNR-Italic','timesi.ttf')]:pdfmetrics.registerFont(TTFont(name,str(Path('C:/Windows/Fonts')/file)))
pdfmetrics.registerFontFamily('TNR',normal='TNR',bold='TNR-Bold',italic='TNR-Italic',boldItalic='TNR-Bold')
s=d.sections[0];left=s.left_margin.pt;right=s.right_margin.pt;top=s.top_margin.pt;bottom=s.bottom_margin.pt;width=s.page_width.pt-left-right
out=source.with_suffix('.pdf');pdf=SimpleDocTemplate(str(out),pagesize=(s.page_width.pt,s.page_height.pt),leftMargin=left,rightMargin=right,topMargin=top,bottomMargin=bottom,title='PikirLens жобасы бойынша есеп',author='Әуелхан Жанат')
flow=[];groups=[[]]
def put(x):groups[-1].append(x)
for el in d._element.body:
 if el.tag==qn('w:p'):
  p=DParagraph(el,d)
  if el.xpath('.//w:br[@w:type="page"]'):
   groups.append([]);continue
  pics=el.xpath('.//a:blip')
  if pics:
   for b in pics:
    part=d.part.related_parts[b.get(qn('r:embed'))]
    ext=el.xpath('.//wp:extent')[0];w=int(ext.get('cx'))/12700;h=int(ext.get('cy'))/12700
    put(Image(BytesIO(part.blob),width=w,height=h,hAlign='CENTER'))
   continue
  text=p.text
  if not text.strip():put(Spacer(1,16.1));continue
  head=p.style.name.startswith('Heading')
  size=16 if head else next((r.font.size.pt for r in p.runs if r.font.size),14)
  bold=head or (p.runs and all(r.bold for r in p.runs if r.text.strip()))
  align={1:1,2:2,3:4}.get(p.alignment,0)
  style=ParagraphStyle('p',fontName='TNR-Bold' if bold else 'TNR',fontSize=size,leading=size*1.15,alignment=align,spaceBefore=8 if head else 0,spaceAfter=10 if head else 7,firstLineIndent=0 if head or align==1 else 25,splitLongWords=True)
  put(Paragraph(escape(text).replace('\n','<br/>'),style))
 elif el.tag==qn('w:tbl'):
  tab=DTable(el,d);rows=[]
  for ri,row in enumerate(tab.rows):
   rows.append([Paragraph(escape(c.text).replace('\n','<br/>'),ParagraphStyle('c',fontName='TNR-Bold' if ri==0 else 'TNR',fontSize=11,leading=12.1)) for c in row.cells])
  t=Table(rows,colWidths=[width/len(rows[0])]*len(rows[0]),repeatRows=1,hAlign='LEFT')
  t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.HexColor('#d9d9d9')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef3')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));put(t)
for i,g in enumerate(groups):
 if i:flow.append(PageBreak())
 flow.extend(g)
def footer(c,doc):
 if doc.page>1:c.setFont('TNR',10);c.drawCentredString(s.page_width.pt/2,30,str(doc.page))
pdf.build(flow,onFirstPage=footer,onLaterPages=footer)
r=PdfReader(out);print('PDF pages',len(r.pages));print('Explicit groups',len(groups));print(out)
for i,page in enumerate(r.pages,1): print(i,len(page.extract_text() or ''),(page.extract_text() or '')[:60].replace('\n',' '))
