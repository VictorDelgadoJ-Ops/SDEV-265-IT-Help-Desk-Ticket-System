ALLOWED_CATEGORIES = ['Hardware', 'Software', 'Network', 'Account']
ALLOWED_PRIORITIES = ['Low', 'Medium', 'High']

def validate_ticket(subject, category, priority, description):
    if subject.strip() == '':
        return False, 'Subject is required.'
    elif description.strip() == '':
        return False, 'Description is required.'
    elif category not in ALLOWED_CATEGORIES:
        return False, 'Invalid category.'
    elif priority not in ALLOWED_PRIORITIES:
        return False, 'Invalid priority level.'
    else:
        return True, 'Ticket valid.'

def test_valid_ticket():
    valid, msg = validate_ticket('Wi-Fi is down', 'Network', 'High', 'Unable to connect to wireless network.')
    assert valid is True
    assert msg == 'Ticket valid.'

def test_missing_subject():
    valid, msg = validate_ticket('', 'Hardware', 'Low','Computer will not turn on.')
    assert valid is False

def test_invalid_priority():
    valid, msg = validate_ticket('Broken keyboard', 'Hardware', 'Urgent', 'Spacebar is stuck.')
    assert valid is False
    assert msg == 'Invalid priority level.'
