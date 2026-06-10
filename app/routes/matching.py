from flask import Blueprint, render_template, flash, request
from flask_login import login_required
from app.models import Item, MatchRecord, Notification
from app import db
from datetime import datetime, timedelta

matching_bp = Blueprint('matching', __name__)

@matching_bp.route('/matching/run')
@login_required
def run_matching():
    found_items = Item.query.filter_by(status='found').all()
    lost_items = Item.query.filter_by(status='lost').all()
    
    matches = []
    for found_item in found_items:
        for lost_item in lost_items:
            score = calculate_match_score(found_item, lost_item)
            if score >= 0.7:
                existing_match = MatchRecord.query.filter(
                    (MatchRecord.found_item_id == found_item.id) & 
                    (MatchRecord.lost_item_id == lost_item.id)
                ).first()
                
                if not existing_match:
                    match_record = MatchRecord(
                        found_item_id=found_item.id,
                        lost_item_id=lost_item.id,
                        score=score
                    )
                    db.session.add(match_record)
                    matches.append({
                        'found_item': found_item,
                        'lost_item': lost_item,
                        'score': score
                    })
    
    db.session.commit()
    
    for match in matches:
        notify_match(match['found_item'], match['lost_item'], match['score'])
    
    flash(f'智能匹配完成，共找到 {len(matches)} 个匹配项', 'success')
    return render_template('matching/match_results.html', matches=matches)

def calculate_match_score(found_item, lost_item):
    score = 0.0
    
    # 物品类型匹配
    if found_item.item_type == lost_item.item_type:
        score += 0.3
    
    # 地点匹配
    location_score = compare_locations(found_item.location, lost_item.location)
    score += location_score * 0.4
    
    # 时间匹配
    time_diff = abs((found_item.found_time - lost_item.found_time).total_seconds())
    time_score = max(0, 1 - time_diff / (7 * 24 * 3600))
    score += time_score * 0.3
    
    return round(score, 2)

def compare_locations(loc1, loc2):
    if loc1 == loc2:
        return 1.0
    elif loc1 in loc2 or loc2 in loc1:
        return 0.7
    else:
        return 0.0

def notify_match(found_item, lost_item, score):
    if found_item.finder_id:
        notification = Notification(
            user_id=found_item.finder_id,
            title='找到匹配的失物信息',
            content=f'您捡到的{found_item.item_type}有匹配的失物信息，相似度：{score*100:.0f}%'
        )
        db.session.add(notification)
    
    if lost_item.owner_id:
        notification = Notification(
            user_id=lost_item.owner_id,
            title='找到您丢失的物品',
            content=f'您发布的{lost_item.item_type}有匹配的拾物信息，相似度：{score*100:.0f}%'
        )
        db.session.add(notification)
    
    db.session.commit()

@matching_bp.route('/matching/history')
@login_required
def match_history():
    matches = MatchRecord.query.order_by(MatchRecord.matched_at.desc()).all()
    return render_template('matching/match_history.html', matches=matches)
