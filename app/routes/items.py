from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, current_app
from flask_login import login_required, current_user
from app.models import Item, OperationLog, Notification
from app import db
from datetime import datetime
import os
import uuid
from app.utils.qrcode_generator import generate_qrcode
from app.utils.rfid_reader import read_rfid

items_bp = Blueprint('items', __name__)

@items_bp.route('/')
@login_required
def index():
    items = Item.query.filter_by(status='found').all()
    lost_items = Item.query.filter_by(status='lost').all()
    return render_template('items/index.html', items=items, lost_items=lost_items)

@items_bp.route('/found', methods=['GET', 'POST'])
@login_required
def found_item():
    if request.method == 'POST':
        item_type = request.form['item_type']
        description = request.form['description']
        location = request.form['location']
        found_time = datetime.strptime(request.form['found_time'], '%Y-%m-%dT%H:%M')
        
        photo_path = None
        if 'photo' in request.files and request.files['photo'].filename:
            photo = request.files['photo']
            photo_filename = f"{uuid.uuid4().hex}_{photo.filename}"
            photo_path = os.path.join('uploads', photo_filename)
            photo.save(os.path.join('app', photo_path))
        
        item_code = generate_item_code()
        item = Item(
            item_code=item_code,
            item_type=item_type,
            description=description,
            location=location,
            found_time=found_time,
            photo_path=photo_path,
            status='pending',
            finder_id=current_user.id
        )
        db.session.add(item)
        db.session.commit()
        
        generate_qrcode(item_code, item.id, current_app.config['QR_CODE_FOLDER'])
        
        log = OperationLog(
            item_id=item.id,
            user_id=current_user.id,
            operation_type='found',
            description=f'用户{current_user.name}登记捡拾物品'
        )
        db.session.add(log)
        db.session.commit()
        
        flash('拾物登记成功，等待审核', 'success')
        return redirect(url_for('items.index'))
    
    return render_template('items/found_item.html')

@items_bp.route('/lost', methods=['GET', 'POST'])
@login_required
def lost_item():
    if request.method == 'POST':
        item_type = request.form['item_type']
        description = request.form['description']
        location = request.form['location']
        found_time = datetime.strptime(request.form['found_time'], '%Y-%m-%dT%H:%M')
        
        photo_path = None
        if 'photo' in request.files and request.files['photo'].filename:
            photo = request.files['photo']
            photo_filename = f"{uuid.uuid4().hex}_{photo.filename}"
            photo_path = os.path.join('uploads', photo_filename)
            photo.save(os.path.join('app', photo_path))
        
        item_code = generate_item_code()
        item = Item(
            item_code=item_code,
            item_type=item_type,
            description=description,
            location=location,
            found_time=found_time,
            photo_path=photo_path,
            status='lost',
            owner_id=current_user.id
        )
        db.session.add(item)
        db.session.commit()
        
        log = OperationLog(
            item_id=item.id,
            user_id=current_user.id,
            operation_type='lost',
            description=f'用户{current_user.name}发布寻物信息'
        )
        db.session.add(log)
        db.session.commit()
        
        flash('寻物信息发布成功', 'success')
        return redirect(url_for('items.index'))
    
    return render_template('items/lost_item.html')

@items_bp.route('/item/<int:item_id>')
@login_required
def item_detail(item_id):
    item = Item.query.get_or_404(item_id)
    return render_template('items/item_detail.html', item=item)

@items_bp.route('/scan', methods=['GET', 'POST'])
@login_required
def scan_item():
    if request.method == 'POST':
        scan_type = request.form['scan_type']
        
        if scan_type == 'qrcode':
            item_code = request.form['item_code']
            item = Item.query.filter_by(item_code=item_code).first()
        elif scan_type == 'rfid':
            rfid_tag = read_rfid()
            item = Item.query.filter_by(rfid_tag=rfid_tag).first()
        
        if item:
            return redirect(url_for('items.item_detail', item_id=item.id))
        else:
            flash('未找到相关物品', 'warning')
    
    return render_template('items/scan.html')

@items_bp.route('/qrcode/<int:item_id>')
@login_required
def get_qrcode(item_id):
    item = Item.query.get_or_404(item_id)
    qrcode_path = os.path.join('qrcodes', f'{item.item_code}.png')
    return send_from_directory('app/qrcodes', f'{item.item_code}.png')

def generate_item_code():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = uuid.uuid4().hex[:6].upper()
    return f'ITEM{timestamp}{random_suffix}'
