ALLOWED_CATEGORIES = {
    'Physical Equipment': ['Computers', 'Printers', 'Monitors', 'Other hardware'],
    'Software': ['Application issues', 'Software installation requests', 'System errors'],
    'Online Access': ['Account access issues', 'Password resets', 'Permission requests']
}
ALLOWED_PRIORITIES = ['Low', 'Medium', 'High']
ALLOWED_STATUSES = ['Open', 'In Progress', 'Resolved']

def validate_ticket(title, category, subcategory, priority, description):
    if title.strip() == '':
        return False, 'Title is required.'
    elif description.strip() == '':
        return False, 'Description is required.'
    elif category not in ALLOWED_CATEGORIES:
        return False, 'Invalid category.'
    elif subcategory not in ALLOWED_CATEGORIES[category]:
        return False, 'Invalid subcategory.'
    elif priority not in ALLOWED_PRIORITIES:
        return False, 'Invalid priority level.'
    else:
        return True, 'Ticket valid.'

def validate_status_update(new_status):
    if new_status in ALLOWED_STATUSES:
        return True, 'Status updated.'
    else:
        return False, 'Invalid status.'

def test_valid_ticket():
    valid, msg = validate_ticket('Cannot Access Email', 'Online Access', 'Account access issues', 'High', 'Outlook login fails with password error.')
    assert valid is True
    assert msg == 'Ticket valid.'

def test_missing_title():
    valid, msg = validate_ticket('', 'Physical Equipment', 'Computers', 'Low', 'Computer will not turn on.')
    assert valid is False

def test_invalid_subcategory():
    valid, msg = validate_ticket('Broken keyboard', 'Physical Equipment', 'Password resets', 'Medium', 'Spacebar key is stuck.')
    assert valid is False
    assert msg == 'Invalid subcategory.'

def test_ticket_status_management():
    valid, msg = validate_status_update('In Progress')
    assert valid is True

    invalid, msg = validate_status_update('Deleted')
    assert invalid is False
    assert msg == 'Invalid status.'
