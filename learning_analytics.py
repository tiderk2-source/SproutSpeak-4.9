"""Scoped learning summaries, weighted comparison and an explainable expert system.

This module trains no model. Speech scores measure recognized text, not phonemes.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
import math

from speech_engine import normalized


CRITERIA = {
    'need': ('Қайталау қажеттілігі', 'Бағаланған сөздер үшін (5 − орташа жұлдыз) / 4; дерек жоқ болса 0,5.'),
    'spacing': ('Үзіліс ұзақтығы', 'Соңғы әрекеттен бері өткен күн / 14, ең көбі 1; жаңа сөз үшін 1.'),
    'ease': ('Бастау жеңілдігі', 'Жеңіл = 1; Орташа = 0,6; Қиын = 0,2.'),
    'novelty': ('Жаңа сөз', 'Қолжетімді оқу тарихында әрекет жоқ болса 1, әйтпесе 0.'),
}
DEFAULT_WEIGHTS = {'need': 40, 'spacing': 25, 'ease': 20, 'novelty': 15}
LIMITATION = ('Жұлдыздар танылған мәтіннің сөзге сәйкестігін көрсетеді. '
              'Ұсынымдар ережелерге негізделген; бұл дыбысты дұрыс айту диагнозы емес. '
              'Сөз өзгертілсе, бұрынғы сөздің сақталған нәтижесі жаңа сөздің ұсынымына қосылмайды.')


def normalize_weights(weights=None):
    values = DEFAULT_WEIGHTS if weights is None else weights
    if set(values) != set(CRITERIA):
        raise ValueError('Барлық төрт критерийдің салмағын көрсетіңіз.')
    try:
        numbers = {key: float(values[key]) for key in CRITERIA}
    except (ValueError, TypeError):
        raise ValueError('Салмақтар сан болуы керек.') from None
    if any(not math.isfinite(v) or not 0 <= v <= 100 for v in numbers.values()):
        raise ValueError('Әр салмақ 0–100 аралығында болуы керек.')
    total = sum(numbers.values())
    if total <= 0:
        raise ValueError('Кемінде бір критерийдің салмағы нөлден жоғары болсын.')
    return {key: value / total for key, value in numbers.items()}


def event_day(row):
    try:
        return date.fromisoformat(str(row.get('created_at', ''))[:10])
    except (TypeError, ValueError):
        return None


def load_profile_history(db, actor, user_id=None, limit=None):
    """Authorize an exact profile BEFORE retrieving either results or alternatives."""
    current = db.current(actor)
    target = current.get('id') if user_id is None else user_id
    if not isinstance(target, int) or isinstance(target, bool) or target <= 0:
        raise ValueError('Талдау үшін тіркелген жеке профиль қажет.')
    allowed = db.result_scope(current, target)
    if allowed is not None and target not in allowed:
        raise ValueError('Бұл профильдің нәтижелеріне рұқсат жоқ.')
    profile = db.current({'id': target})
    count = None if limit is None else max(1, min(1000, int(limit)))
    voice = db.speech_for(current, target, limit=count)
    manual = db.results_for(current, target)[:count]
    if any(row.get('user_id') != target for row in voice + manual):
        raise ValueError('Талдау деректері таңдалған профильге сәйкес емес.')
    return {'profile': {'id': target, 'name': profile.get('display_name') or profile['username']},
            'voice': voice, 'manual': manual, 'exercises': db.visible_exercises(profile),
            'history_limit': count}


def _filtered(rows, days, today):
    start = today - timedelta(days=days - 1) if days else date.min
    return [r for r in rows if (event_day(r) is not None and start <= event_day(r) <= today)]


def _scored(rows):
    return [r for r in rows if r.get('status') == 'scored' and
            isinstance(r.get('stars'), (int, float)) and 1 <= r['stars'] <= 5]


def _same_target_word(row, exercise, key='expected'):
    """An editable exercise ID is not an immutable identity for the target word."""
    return (row.get('exercise_id') == exercise['id'] and
            normalized(row.get(key, '')) == normalized(exercise['word']))


def summarize(voice, manual, exercises, today):
    scored = _scored(voice)
    by_day = defaultdict(lambda: {'voice': 0, 'manual': 0, 'repetitions': 0, 'stars': []})
    for row in voice:
        day = event_day(row)
        if day is None: continue
        by_day[day.isoformat()]['voice'] += 1
        if row in scored: by_day[day.isoformat()]['stars'].append(row['stars'])
    for row in manual:
        day = event_day(row)
        if day is None: continue
        by_day[day.isoformat()]['manual'] += 1
        by_day[day.isoformat()]['repetitions'] += max(0, int(row.get('done_reps', 0)))
    daily = []
    for day, item in sorted(by_day.items()):
        daily.append({'date': day, 'voice': item['voice'], 'manual': item['manual'],
                      'repetitions': item['repetitions'],
                      'mean_stars': round(sum(item['stars']) / len(item['stars']), 2) if item['stars'] else None})
    exercise_map = {e['id']: e for e in exercises}
    letters = defaultdict(list)
    for row in scored:
        exercise = exercise_map.get(row.get('exercise_id'))
        # Keep historical scores in overall totals, but never relabel an old
        # target word with the letter of a subsequently edited exercise.
        letter = exercise.get('letter') if exercise and _same_target_word(row, exercise) else None
        letters[letter or '—'].append(row['stars'])
    return {'voice_attempts': len(voice), 'scored_attempts': len(scored),
            'unscored_attempts': len(voice) - len(scored), 'manual_attempts': len(manual),
            'manual_repetitions': sum(max(0, int(r.get('done_reps', 0))) for r in manual),
            'completed_manual': sum(bool(r.get('finished')) for r in manual),
            'mean_stars': round(sum(r['stars'] for r in scored) / len(scored), 2) if scored else None,
            'daily': daily, 'letters': [{'letter': k, 'mean_stars': round(sum(v) / len(v), 2),
                                        'count': len(v)} for k, v in sorted(letters.items())]}


def compare_exercises(exercises, voice, manual, weights=None, today=None):
    """Weighted sum of four explicitly bounded [0,1] benefit criteria."""
    today = today or date.today()
    normalized = normalize_weights(weights)
    ranked = []
    for exercise in exercises:
        spoken = [r for r in voice if _same_target_word(r, exercise)]
        repeated = [r for r in manual if _same_target_word(r, exercise, 'word')]
        scored = _scored(spoken)
        mean = sum(r['stars'] for r in scored) / len(scored) if scored else None
        dates = [event_day(r) for r in spoken + repeated if event_day(r) is not None]
        last = max(dates) if dates else None
        criteria = {
            'need': (5 - mean) / 4 if mean is not None else .5,
            'spacing': min(1.0, max(0, (today - last).days) / 14) if last else 1.0,
            'ease': {'Жеңіл': 1.0, 'Орташа': .6, 'Қиын': .2}.get(exercise.get('level'), .6),
            'novelty': 0.0 if dates else 1.0,
        }
        contributions = {key: normalized[key] * criteria[key] * 100 for key in CRITERIA}
        ranked.append({'exercise_id': exercise['id'], 'word': exercise['word'],
                       'letter': exercise.get('letter', ''), 'level': exercise.get('level', ''),
                       'mean_stars': round(mean, 2) if mean is not None else None,
                       'scored_attempts': len(scored), 'voice_attempts': len(spoken),
                       'manual_attempts': len(repeated), 'last_date': last.isoformat() if last else None,
                       'criteria': criteria, 'contributions': contributions,
                       'score': round(sum(contributions.values()), 4)})
    # A stable ID tie-break makes equal scores reproducible without implying superiority.
    ranked.sort(key=lambda r: (-r['score'], r['exercise_id']))
    return ranked


def recommend(ranked, voice, manual):
    """Project-specific expert rules with evidence, confidence and limitations."""
    if not ranked:
        return {'rule': 'no_exercises', 'exercise_id': None, 'title': 'Жаттығу жоқ',
                'explanation': 'Қолжетімді жаттығу қосылғаннан кейін ұсыным пайда болады.', 'confidence': 'Дерек жоқ'}
    recent = sorted(voice, key=lambda r: str(r.get('created_at', '')), reverse=True)[:3]
    unscored = [r for r in recent if r.get('status') != 'scored']
    if len(recent) >= 2 and len(unscored) >= 2:
        return {'rule': 'recording_quality', 'exercise_id': None, 'title': 'Алдымен жазбаны тексеріңіз',
                'explanation': 'Соңғы үш дауыс әрекетінің кемінде екеуі бағаланбаған. '
                'Тыныш жерде микрофонды тексеріп, қысқа сөзді қайта айтып көріңіз; бұл қабілет бағасы емес.',
                'confidence': 'Жазба сапасына қатысты ереже'}
    weak = [r for r in ranked if r['scored_attempts'] and r['mean_stars'] < 4]
    choice = weak[0] if weak else ranked[0]
    count = choice['scored_attempts']
    if weak:
        explanation = (f"Осы сөздің {count} бағаланған әрекетінде орташа сәйкестік {choice['mean_stars']}/5. "
                       'Қайта жаттығуды қажет ететін сөздердің арасынан ағымдағы салмақтар бойынша таңдалды.')
        rule = 'repeat_low_match'
    elif not voice and not manual:
        explanation = ('Оқу тарихында нәтиже жоқ. Бастапқы таңдау сөздің жеңілдігі мен жаңа болуына сүйенеді; '
                       'жеке қабілетіңіз әлі бағаланған жоқ.')
        rule = 'starter'
    else:
        explanation = ('Қайталау қажеттілігі, үзіліс, жеңілдік және жаңа сөз критерийлері бойынша келесі жаттығу ұсынылды. '
                       'Салмақтарды өзгерткенде таңдау да өзгеруі мүмкін.')
        rule = 'weighted_next'
    return {'rule': rule, 'exercise_id': choice['exercise_id'], 'title': choice['word'].capitalize(),
            'explanation': explanation,
            'confidence': 'Алдын ала ұсыным: бағаланған әрекет аз' if count < 3 else f'Негізі: {count} бағаланған әрекет'}


def analyze_profile(history, weights=None, days=30, today=None):
    today = today or date.today()
    if days is not None and (not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= 3660):
        raise ValueError('Талдау кезеңі дұрыс емес.')
    voice = _filtered(history['voice'], days, today)
    manual = _filtered(history['manual'], days, today)
    all_voice = _filtered(history['voice'], None, today)
    all_manual = _filtered(history['manual'], None, today)
    ranked = compare_exercises(history['exercises'], all_voice, all_manual, weights, today)
    return {'kind': 'exercise_comparison_v1', 'profile_id': history['profile']['id'],
            'profile_name': history['profile']['name'], 'generated_at': datetime.now().astimezone().isoformat(timespec='seconds'),
            'period_days': days, 'history_limit': history.get('history_limit', 1000),
            'normalized_weights': normalize_weights(weights), 'ranked': ranked,
            'summary': summarize(voice, manual, history['exercises'], today),
            'recommendation': recommend(ranked, all_voice, all_manual), 'limitation': LIMITATION}
