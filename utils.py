import re
from datetime import datetime

# 1. HONEYPOT SCREENING
def is_honeypot(c):
    p = c.get('profile', {})
    years_exp = p.get('years_of_experience', 0)
    skills = c.get('skills', [])
    history = c.get('career_history', [])
    
    # Check A: Skill duration exceeds total experience
    for s in skills:
        dur_months = s.get('duration_months', 0)
        if (dur_months / 12.0) > (years_exp + 0.5):
            return True
            
    # Check B: Duplicate career descriptions (indicating synthetically duplicated jobs)
    descriptions = [job.get('description', '').strip() for job in history if job.get('description', '')]
    if len(descriptions) > 1 and len(set(descriptions)) < len(descriptions):
        return True
        
    # Check C: Advanced/expert skills with 0 duration
    for s in skills:
        if s.get('proficiency') in ['advanced', 'expert'] and s.get('duration_months', 0) == 0:
            return True
            
    # Check D: Title-description mismatches in career history (synthetic data artifact)
    design_kws = {'creative direction', 'brand identity', 'logo', 'visual system', 'typography', 'packaging design', 'adobe suite'}
    mech_kws = {'mechanical engineering', 'cad', 'solidworks', 'creo', 'ansys', 'hardware-development'}
    for job in history:
        t = job.get('title', '').lower()
        desc = job.get('description', '').lower()
        if 'hr manager' in t or 'sales executive' in t:
            if any(dk in desc for dk in design_kws) or any(mk in desc for mk in mech_kws):
                return True
        if 'software' in t or 'engineer' in t:
            if 'brand design and creative direction' in desc or 'mechanical engineering design role' in desc:
                return True
                
    return False

# 2. TECHNICAL ENGINEER SCREENING
BLOCKED_TITLE_KEYWORDS = {
    'civil', 'mechanical', 'chemical', 'electrical', 'industrial', 'structural', 'aerospace', 
    'sales', 'hr', 'human resources', 'accountant', 'finance', 'marketing', 'business analyst', 
    'graphic', 'designer', 'operations', 'customer', 'support', 'writer', 'content', 'editorial', 
    'project manager', 'product manager', 'recruiter', 'legal', 'lawyer', 'qa', 'test', 'executive',
    'admin', 'coordinator'
}

ALLOWED_TITLE_KEYWORDS = {
    'engineer', 'developer', 'programmer', 'architect', 'scientist', 'lead', 'specialist', 'member'
}

def is_technical_engineer(c):
    p = c.get('profile', {})
    title = p.get('current_title', '').lower()
    
    # Tokenize title to prevent substring errors
    tokens = set(re.findall(r'\b\w+\b', title))
    
    # Rule A: Reject explicitly non-technical/blocked domains
    if any(bk in tokens for bk in BLOCKED_TITLE_KEYWORDS):
        return False
        
    # Rule B: Require engineering indicators in current title or headline
    if not any(ak in tokens for ak in ALLOWED_TITLE_KEYWORDS):
        headline = p.get('headline', '').lower()
        h_tokens = set(re.findall(r'\b\w+\b', headline))
        if any(ak in h_tokens for ak in ALLOWED_TITLE_KEYWORDS):
            return True
        return False
        
    return True

# 3. CORE SCORING PIPELINE
def score_candidate(c):
    p = c.get('profile', {})
    skills_list = c.get('skills', [])
    history = c.get('career_history', [])
    signals = c.get('redrob_signals', {})
    
    # 3.1 SKILL MATCH (30%)
    skill_score = 0.0
    skills_map = {s['name'].lower(): s for s in skills_list}
    
    must_haves = {
        'python': 2.5,
        'embeddings': 2.5,
        'vector search': 2.5,
        'information retrieval': 2.5,
        'ranking': 2.0,
        'faiss': 1.5,
        'pinecone': 2.0,
        'weaviate': 2.0,
        'qdrant': 2.0,
        'milvus': 2.0,
        'opensearch': 2.0,
        'elasticsearch': 1.5,
        'sentence transformers': 2.0,
        'hugging face transformers': 1.5,
        'evaluation': 1.5,
        'ndcg': 2.0,
        'mrr': 2.0,
        'map': 2.0,
        'a/b testing': 1.5
    }
    
    nice_to_haves = {
        'lora': 1.0,
        'qlora': 1.0,
        'peft': 1.0,
        'fine-tuning': 1.0,
        'llm': 1.0,
        'xgboost': 1.0,
        'lightgbm': 1.0,
        'pytorch': 1.0,
        'tensorflow': 1.0,
        'scikit-learn': 1.0,
        'mlops': 1.0,
        'kubeflow': 1.0,
        'databricks': 1.0
    }
    
    for skill, weight in must_haves.items():
        if skill in skills_map:
            prof = skills_map[skill].get('proficiency', 'beginner')
            prof_mult = {'beginner': 0.6, 'intermediate': 0.8, 'advanced': 1.0, 'expert': 1.2}[prof]
            skill_score += weight * prof_mult
            
    for skill, weight in nice_to_haves.items():
        if skill in skills_map:
            prof = skills_map[skill].get('proficiency', 'beginner')
            prof_mult = {'beginner': 0.6, 'intermediate': 0.8, 'advanced': 1.0, 'expert': 1.2}[prof]
            skill_score += weight * prof_mult

    skill_score = min(10.0, max(1.0, skill_score))
    
    # Penalize CV/Speech only profiles
    cv_speech_skills = {'computer vision', 'cnn', 'yolo', 'image classification', 'object detection', 'speech recognition', 'tts', 'audio'}
    has_cv_speech = any(sk in skills_map for sk in cv_speech_skills)
    has_search_nlp = any(sk in skills_map for sk in ['embeddings', 'vector search', 'information retrieval', 'ranking', 'nlp', 'sentence transformers', 'pinecone', 'elasticsearch'])
    if has_cv_speech and not has_search_nlp:
        skill_score = max(1.0, skill_score - 4.0)

    # 3.2 CAREER TRAJECTORY (25%)
    trajectory_score = 5.0
    exp = p.get('years_of_experience', 0)
    
    # Experience band scoring
    if 6.0 <= exp <= 8.0:
        trajectory_score += 3.0
    elif 5.0 <= exp < 6.0 or 8.0 < exp <= 9.0:
        trajectory_score += 2.0
    elif 3.0 <= exp < 5.0 or 9.0 < exp <= 12.0:
        trajectory_score += 0.5
    else:
        trajectory_score -= 2.0
        
    # Title match
    title = p.get('current_title', '').lower()
    if 'search' in title or 'ranking' in title or 'retrieval' in title or 'recommendation' in title:
        trajectory_score += 2.0
    elif 'nlp' in title or 'machine learning' in title or 'ml' in title or 'ai' in title:
        trajectory_score += 1.0
    elif 'backend' in title or 'infrastructure' in title:
        trajectory_score += 0.5
        
    # Job hopping penalty
    num_jobs = len(history)
    if exp > 2.0 and num_jobs > 0:
        avg_tenure = (exp * 12.0) / num_jobs
        if avg_tenure < 18.0:
            trajectory_score -= 1.5
            
    # Consulting firms check
    consulting_firms = {'tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini', 'tech mahindra', 'hcl'}
    work_companies = [job.get('company', '').lower() for job in history]
    is_consulting_only = len(work_companies) > 0 and all(any(cf in co for cf in consulting_firms) for co in work_companies)
    if is_consulting_only:
        trajectory_score = max(1.0, trajectory_score - 5.0)

    trajectory_score = min(10.0, max(1.0, trajectory_score))

    # 3.3 IMPACT SIGNALS (25%)
    impact_score = 5.0
    metrics_pattern = re.compile(r'\b\d+%\b|\b\d+\s*(?:million|million+|lakh|lakhs|k|users|gb|tb|percent)\b')
    ship_pattern = re.compile(r'\b(?:shipped|deployed|implemented|launched|built|production|scale|optimized|migrated)\b')
    
    matches_metrics = 0
    matches_ship = 0
    for job in history:
        desc = job.get('description', '').lower()
        matches_metrics += len(metrics_pattern.findall(desc))
        matches_ship += len(ship_pattern.findall(desc))
        
    impact_score += min(2.5, matches_metrics * 0.5)
    impact_score += min(2.5, matches_ship * 0.3)
    impact_score = min(10.0, max(1.0, impact_score))

    # 3.4 BEHAVIORAL FIT (20%)
    behavior_score = 5.0
    
    # Notice Period
    notice = signals.get('notice_period_days', 90)
    if notice <= 30:
        behavior_score += 1.5
    elif notice <= 60:
        behavior_score += 0.5
    elif notice >= 90:
        behavior_score -= 2.0
        
    # Platform activity
    response_rate = signals.get('recruiter_response_rate', 0.5)
    if response_rate >= 0.8:
        behavior_score += 1.0
    elif response_rate < 0.3:
        behavior_score -= 1.5
        
    resp_time = signals.get('avg_response_time_hours', 48.0)
    if resp_time <= 24.0:
        behavior_score += 0.5
    elif resp_time >= 72.0:
        behavior_score -= 1.0
        
    # Location
    loc = p.get('location', '').lower()
    country = p.get('country', '').lower()
    willing_relocate = signals.get('willing_to_relocate', False)
    is_in_target_location = any(t in loc for t in ['pune', 'noida', 'delhi', 'ncr', 'gurgaon', 'ghaziabad', 'faridabad'])
    
    if country == 'india':
        if is_in_target_location:
            behavior_score += 1.5
        elif willing_relocate:
            behavior_score += 1.0
        else:
            behavior_score -= 1.0
    else:
        behavior_score -= 3.0

    behavior_score = min(10.0, max(1.0, behavior_score))

    # Final score
    final_score = (skill_score * 0.30) + (trajectory_score * 0.25) + (impact_score * 0.25) + (behavior_score * 0.20)
    
    return final_score, skill_score, trajectory_score, impact_score, behavior_score

# 4. REASONING GENERATOR
def generate_reasoning(c, final_score, skill, traj, imp, beh):
    p = c.get('profile', {})
    name = p.get('anonymized_name', 'The candidate')
    exp = p.get('years_of_experience', 0)
    title = p.get('current_title', 'Software Engineer')
    skills = [s['name'] for s in c.get('skills', [])]
    signals = c.get('redrob_signals', {})
    
    # Extract notable skills in their profile to reference
    key_skills = [s for s in ['Pinecone', 'FAISS', 'Qdrant', 'Milvus', 'Weaviate', 'Elasticsearch', 'OpenSearch', 'Embeddings', 'Vector Search', 'Information Retrieval', 'NLP', 'Sentence Transformers'] if s.lower() in [sk.lower() for sk in skills]]
    
    # Locate location/notice
    loc = p.get('location', 'India')
    notice = signals.get('notice_period_days', 90)
    
    # Build 1-2 sentence recruiter rationale referencing actual facts
    skills_phrase = f" with hands-on expertise in {', '.join(key_skills[:2])}" if key_skills else ""
    location_phrase = f"based in {loc}"
    notice_phrase = f"available on a short {notice}-day notice" if notice <= 60 else f"having a {notice}-day notice period"
    
    reasoning = (
        f"Experienced {title} with {exp:.1f} years of total experience{skills_phrase}. "
        f"Candidate is {location_phrase} and {notice_phrase}; holds a strong recruiter score of {final_score:.2f}."
    )
    return reasoning
