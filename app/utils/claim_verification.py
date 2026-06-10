from app.models import Claim, User
from datetime import datetime, timedelta

def calculate_claim_risk(claim, item):
    """计算认领申请的风险评分 (0-100, 越高越可疑)"""
    risk_score = 0.0
    risk_factors = []
    
    # 1. 特征匹配度评估 (权重30)
    feature_score = evaluate_feature_match(claim, item)
    risk_score += (1 - feature_score) * 30
    if feature_score < 0.5:
        risk_factors.append('特征描述与物品不符')
    
    # 2. 用户历史成功率 (权重25)
    history_score = evaluate_user_history(claim.claimant_id, exclude_claim_id=claim.id)
    risk_score += (1 - history_score) * 25
    if history_score < 0.3:
        risk_factors.append('用户历史认领成功率低')
    
    # 3. 认领频率检测 (权重20)
    frequency_score = evaluate_claim_frequency(claim.claimant_id)
    risk_score += (1 - frequency_score) * 20
    if frequency_score < 0.5:
        risk_factors.append('近期认领申请过于频繁')
    
    # 4. 凭证完整性 (权重15)
    proof_score = evaluate_proof_completeness(claim)
    risk_score += (1 - proof_score) * 15
    if proof_score < 0.5:
        risk_factors.append('未提供有效凭证')
    
    # 5. 时间合理性 (权重10)
    time_score = evaluate_time_reasonableness(claim, item)
    risk_score += (1 - time_score) * 10
    
    # 确定风险等级
    risk_score = min(risk_score, 100)
    if risk_score >= 70:
        risk_level = 'high'
    elif risk_score >= 40:
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    return {
        'risk_score': round(risk_score, 1),
        'risk_level': risk_level,
        'risk_factors': risk_factors,
        'feature_score': round(feature_score * 100, 1),
        'history_score': round(history_score * 100, 1),
        'frequency_score': round(frequency_score * 100, 1),
        'proof_score': round(proof_score * 100, 1),
    }

def evaluate_feature_match(claim, item):
    """评估特征匹配度"""
    score = 0.0
    match_count = 0
    total_checks = 0
    
    # 颜色匹配
    if claim.item_color:
        total_checks += 1
        if item.description and claim.item_color.lower() in item.description.lower():
            match_count += 1
    
    # 品牌匹配
    if claim.item_brand:
        total_checks += 1
        if item.description and claim.item_brand.lower() in item.description.lower():
            match_count += 1
    
    # 特征描述匹配
    if claim.item_features:
        total_checks += 1
        if item.description:
            feature_words = claim.item_features.lower().split()
            description_lower = item.description.lower()
            matched_words = [w for w in feature_words if w in description_lower]
            if matched_words:
                match_count += min(len(matched_words) / len(feature_words), 1.0)
    
    # 凭证照片
    if claim.proof_path:
        total_checks += 1
        match_count += 1
    
    if total_checks == 0:
        return 0.0
    
    return match_count / total_checks

def evaluate_user_history(user_id, exclude_claim_id=None):
    """评估用户历史认领成功率
    
    只统计有明确结果的记录（approved/completed/rejected），
    pending状态的记录不计入分母。
    """
    query = Claim.query.filter_by(claimant_id=user_id)
    if exclude_claim_id:
        query = query.filter(Claim.id != exclude_claim_id)
    
    # 只统计已完结的记录（pending不算）
    finished_statuses = ['approved', 'completed', 'rejected']
    claims = query.filter(Claim.status.in_(finished_statuses)).all()
    
    if not claims:
        return 0.5  # 新用户默认中等
    
    approved = sum(1 for c in claims if c.status in ['approved', 'completed'])
    total = len(claims)
    
    return approved / total

def evaluate_claim_frequency(user_id):
    """评估认领频率"""
    recent_claims = Claim.query.filter(
        Claim.claimant_id == user_id,
        Claim.claim_time >= datetime.utcnow() - timedelta(days=7)
    ).all()
    
    if len(recent_claims) == 0:
        return 1.0
    elif len(recent_claims) <= 2:
        return 0.8
    elif len(recent_claims) <= 5:
        return 0.4
    else:
        return 0.1

def evaluate_proof_completeness(claim):
    """评估凭证完整性"""
    score = 0.0
    
    if claim.item_color:
        score += 0.25
    if claim.item_brand:
        score += 0.25
    if claim.item_features:
        score += 0.25
    if claim.proof_path:
        score += 0.25
    
    return score

def evaluate_time_reasonableness(claim, item):
    """评估时间合理性"""
    time_diff = abs((claim.claim_time - item.found_time).total_seconds())
    
    # 7天内认领视为合理
    if time_diff <= 7 * 24 * 3600:
        return 1.0
    # 30天内
    elif time_diff <= 30 * 24 * 3600:
        return 0.7
    # 超过30天
    else:
        return 0.3
