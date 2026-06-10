from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Item, Claim, User, Location
from app import db
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64

stats_bp = Blueprint('stats', __name__)

@stats_bp.route('/stats')
@login_required
def stats_dashboard():
    if not current_user.is_admin():
        from flask import flash, redirect, url_for
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    # 统计数据
    stats = {
        'total_items': Item.query.count(),
        'found_items': Item.query.filter_by(status='found').count(),
        'lost_items': Item.query.filter_by(status='lost').count(),
        'returned_items': Item.query.filter_by(status='returned').count(),
        'total_claims': Claim.query.count(),
        'approved_claims': Claim.query.filter_by(status='approved').count(),
        'completed_claims': Claim.query.filter_by(status='completed').count(),
        'total_users': User.query.count(),
        'active_users': User.query.filter_by(is_active=True).count()
    }
    
    # 计算认领成功率
    # 审核通过率 = (approved + completed) / 已完结总数（approved/completed/rejected都算已完结）
    # 认领成功率 = completed / 总claim数（只有真正完成领取的才算成功）
    finished_claims = Claim.query.filter(Claim.status.in_(['approved', 'completed', 'rejected'])).count()
    approved_and_completed = stats['approved_claims'] + stats['completed_claims']
    if finished_claims > 0:
        stats['approval_rate'] = round(approved_and_completed / finished_claims * 100, 2)  # 审核通过率
    else:
        stats['approval_rate'] = 0
    
    if stats['total_claims'] > 0:
        stats['success_rate'] = round(stats['completed_claims'] / stats['total_claims'] * 100, 2)  # 认领成功率（completed/总数）
    else:
        stats['success_rate'] = 0
    
    # 热点区域统计
    location_stats = get_location_stats()
    
    # 月度趋势
    monthly_data = get_monthly_trend()
    
    # 物品类型分布
    type_stats = get_item_type_stats()
    
    return render_template('stats/dashboard.html', 
                           stats=stats,
                           location_stats=location_stats,
                           monthly_data=monthly_data,
                           type_stats=type_stats)

def get_location_stats():
    result = db.session.query(
        Item.location,
        db.func.count(Item.id).label('count')
    ).group_by(Item.location).order_by(db.desc('count')).limit(10).all()
    
    return [{'location': r[0], 'count': r[1]} for r in result]

def get_monthly_trend():
    data = []
    for i in range(6):
        date = datetime.now() - timedelta(days=i*30)
        month_start = date.replace(day=1, hour=0, minute=0, second=0)
        month_end = (month_start + timedelta(days=32)).replace(day=1)
        
        found_count = Item.query.filter(
            Item.status == 'found',
            Item.created_at >= month_start,
            Item.created_at < month_end
        ).count()
        
        lost_count = Item.query.filter(
            Item.status == 'lost',
            Item.created_at >= month_start,
            Item.created_at < month_end
        ).count()
        
        data.append({
            'month': month_start.strftime('%Y-%m'),
            'found': found_count,
            'lost': lost_count
        })
    
    return data[::-1]

def get_item_type_stats():
    result = db.session.query(
        Item.item_type,
        db.func.count(Item.id).label('count')
    ).group_by(Item.item_type).order_by(db.desc('count')).all()
    
    return [{'type': r[0], 'count': r[1]} for r in result]

@stats_bp.route('/stats/charts/monthly')
@login_required
def monthly_chart():
    monthly_data = get_monthly_trend()
    months = [d['month'] for d in monthly_data]
    found_counts = [d['found'] for d in monthly_data]
    lost_counts = [d['lost'] for d in monthly_data]
    
    plt.figure(figsize=(10, 6))
    plt.plot(months, found_counts, marker='o', label='捡拾物品')
    plt.plot(months, lost_counts, marker='o', label='丢失物品')
    plt.xlabel('月份')
    plt.ylabel('数量')
    plt.title('月度物品统计趋势')
    plt.legend()
    plt.grid(True)
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    img_data = base64.b64encode(buf.getvalue()).decode()
    
    return f'<img src="data:image/png;base64,{img_data}" />'

@stats_bp.route('/stats/charts/location')
@login_required
def location_chart():
    location_stats = get_location_stats()
    locations = [l['location'] for l in location_stats]
    counts = [l['count'] for l in location_stats]
    
    plt.figure(figsize=(10, 6))
    plt.bar(locations, counts)
    plt.xlabel('地点')
    plt.ylabel('数量')
    plt.title('热点区域分布')
    plt.xticks(rotation=45)
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    img_data = base64.b64encode(buf.getvalue()).decode()
    
    return f'<img src="data:image/png;base64,{img_data}" />'
