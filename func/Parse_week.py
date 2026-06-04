from datetime import date, datetime, timedelta


def parse_week_param(week_str):
    """
    'today' -> (понедельник этой недели, воскресенье)
    'YYYY-MM-DD' -> неделя, содержащая эту дату
    None / невалидное -> None
    """
    if not week_str:
        return None

    if week_str == 'today':
        ref = date.today()
    else:
        try:
            ref = datetime.fromisoformat(week_str).date()
        except (ValueError, TypeError):
            return None

    monday = ref - timedelta(days=ref.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday