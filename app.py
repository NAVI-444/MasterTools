import io
import os
import numpy as np
import pandas as pd
import pikepdf
from flask import Flask, render_template, request, jsonify, send_file
from pypdf import PdfWriter, PdfReader
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

app = Flask(__name__)

# --- المسارات الرئيسية (Main Routes) ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/unlock-pdf', methods=['POST'])
def unlock_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "لم يتم اختيار ملف"}), 400
    
    file = request.files['file']
    password = request.form.get('password')
    
    if not password:
        return jsonify({"error": "كلمة السر مطلوبة لفك القفل"}), 400

    try:
        # استخدام pikepdf لفك القفل باحترافية
        with pikepdf.open(file, password=password) as pdf:
            output = io.BytesIO()
            pdf.save(output)
            output.seek(0)
            
            return send_file(
                output, 
                mimetype='application/pdf', 
                as_attachment=True, 
                download_name="Unlocked_MasterTools.pdf"
            )
    except pikepdf.PasswordError:
        return jsonify({"error": "كلمة السر غير صحيحة"}), 403
    except Exception as e:
        print(f"PikePDF Error: {str(e)}")
        return jsonify({"error": "فشل فك القفل: تأكد من صحة الملف"}), 500
        
@app.route('/tools/text-toolkit')
def text_toolkit_page():
    return render_template('text-toolkit.html')

@app.route('/tools/excel-to-json')
def excel_to_json_page():
    return render_template('excel-to-json.html')

@app.route('/tools/merge-pdf')
def merge_pdf_page():
    """هذه الصفحة تضم الآن كل أدوات الـ PDF في مكان واحد"""
    return render_template('merge-pdf.html')


# --- منطق الأدوات (Backend Logic) ---

# 1. تحويل Excel إلى JSON
@app.route('/api/convert-excel', methods=['POST'])
def convert_excel_logic():
    file = request.files.get('file')
    if not file:
        return jsonify({"error": "لم يتم رفع ملف"}), 400
    try:
        df = pd.read_excel(file)
        # تحويل البيانات إلى JSON مع دعم اللغة العربية (ensure_ascii=False)
        json_data = df.to_json(orient='records', indent=4, force_ascii=False)
        return jsonify({"result": json_data})
    except Exception as e:
        return jsonify({"error": f"خطأ في قراءة الملف: {str(e)}"}), 500


# 2. حماية PDF بكلمة سر
@app.route('/api/protect-pdf', methods=['POST'])
def protect_pdf_logic():
    file = request.files.get('file')
    password = request.form.get('password')
    if not file or not password:
        return jsonify({"error": "بيانات ناقصة"}), 400
    try:
        reader = PdfReader(file)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt(password)
        
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Protected_MasterTools.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 3. إضافة علامة مائية (Watermark)
@app.route('/api/watermark-pdf', methods=['POST'])
def watermark_pdf_logic():
    file = request.files.get('file')
    text = request.form.get('text', 'MasterTools')
    if not file:
        return jsonify({"error": "لا يوجد ملف"}), 400
    try:
        # إنشاء العلامة المائية في الذاكرة باستخدام ReportLab
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=letter)
        can.setFont("Helvetica", 40)
        can.setFillGray(0.5, 0.3)
        can.saveState()
        can.translate(300, 400)
        can.rotate(45)
        can.drawCentredString(0, 0, text)
        can.restoreState()
        can.save()
        packet.seek(0)
        
        watermark_pdf = PdfReader(packet)
        watermark_page = watermark_pdf.pages[0]
        
        reader = PdfReader(file)
        writer = PdfWriter()
        for page in reader.pages:
            page.merge_page(watermark_page)
            writer.add_page(page)
            
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Watermarked.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 4. ضغط ملف PDF
@app.route('/api/compress-pdf', methods=['POST'])
def compress_pdf_logic():
    file = request.files.get('file')
    if not file: 
        return jsonify({"error": "لا يوجد ملف"}), 400
    try:
        reader = PdfReader(file)
        writer = PdfWriter()

        for page in reader.pages:
            new_page = writer.add_page(page)
            new_page.compress_content_streams() 
        
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Compressed_MasterTools.pdf")
    except Exception as e:
        return jsonify({"error": f"فشل الضغط: {str(e)}"}), 500


# 5. إعادة ترتيب أو حذف صفحات (المستخدم في الواجهة المرئية)
@app.route('/api/reorder-pdf', methods=['POST'])
def reorder_pdf_logic():
    file = request.files.get('file')
    order_str = request.form.get('pages_order') 
    if not file or not order_str:
        return jsonify({"error": "بيانات ناقصة"}), 400
    
    try:
        reader = PdfReader(file)
        writer = PdfWriter()
        # تحويل "0,2,1" إلى قائمة [0, 2, 1]
        new_order = [int(i) for i in order_str.split(',') if i.strip()]
        
        for idx in new_order:
            if idx < len(reader.pages):
                writer.add_page(reader.pages[idx])
            
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Organized_MasterTools.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 6. دمج ملفات PDF
@app.route('/api/merge-pdf', methods=['POST'])
def merge_pdf_logic():
    files = request.files.getlist('files')
    if len(files) < 2:
        return jsonify({"error": "يرجى اختيار ملفين PDF على الأقل"}), 400
    writer = PdfWriter()
    try:
        for f in files:
            reader = PdfReader(f)
            for page in reader.pages:
                writer.add_page(page)
        
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Merged_MasterTools.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 7. تحويل الصور إلى PDF
@app.route('/api/img-to-pdf', methods=['POST'])
def img_to_pdf_logic():
    files = request.files.getlist('files')
    if not files:
        return jsonify({"error": "لم يتم اختيار صور"}), 400
    try:
        image_list = []
        for f in files:
            img = Image.open(f)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            image_list.append(img)
        
        output = io.BytesIO()
        if image_list:
            image_list[0].save(output, format="PDF", save_all=True, append_images=image_list[1:])
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="Images_to_PDF.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --- الصفحات القانونية ---
@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')

if __name__ == '__main__':
    # تشغيل السيرفر في وضع التصحيح
    app.run(debug=True, port=5000)