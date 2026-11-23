ALLOWED_CATEGORIES=['Hardware','Software','Network','Account']
ALLOWED_PRIORITIES=['Low','Medium','High']
def main():
    print('Running Ticket Submission Tests...')
    print('-')
    test_valid_ticket()
    test_missing_subject()
    test_invalid_priority()
    print('-')
    print('All ticket tests completed.')
def validate_ticket(subject, category, priority, description):
    if subject.strip() == '':
        is_valid = False
        message = 'Subject is required.'
    elif description.strip() == '':
        is_valid = False
        message = 'Description is required.'
    elif category not in ALLOWED_CATEGORIES:
        is_valid = False
        message = 'Invalid category.'
    elif priority not in ALLOWED_PRIORITIES:
        is_valid = False
        message = 'Invalid priority level.'
    else:
        is_valid = True
        message = 'Ticket valid.'
    return is_valid, message
def test_valid_ticket():
    valid, msg = validate_ticket('Wi-Fi is down ','Network', 'High',
 'Unable to connect to  wireless network.')
    if valid and msg == 'Ticket valid.':
        print('PASS: Valid ticket accepted')
    else:
        print(f'FAIL: Valid ticket rejected ({msg})')
def test_missing_subject():
    valid, msg = validate_ticket('', 'Hardware', 'Low','Computer will not turn on.')
    if not valid:
        print('PASS: Missing subject rejected')
    else:
        print('FAIL: Missing subject was accepted')
def test_invalid_priority():
    valid, msg = validate_ticket('Broken keyboard','Hardware','Urgent',
'Spacebar is stuck.')
    if not valid and msg == 'Invalid priority level.':
        print('PASS: Invalid priority rejected')
    else:
        print('FAIL: Invalid priority was accepted')
    if __name__ == '__main__':
    main()

