USER_ROLE='User'
FACULTY_ROLE='Faculty'
MANAGER_ROLE='Manager'
MIN_PASSWORD_LENGTH=8
def main():
    print('Running Authentication and Role Tests')
    print('-')
    test_valid_login()
    test_empty_password()
    test_invalid_email()
    test_allowed_roles()
    test_invalid_role()
    print('-')
    print('All authentication tests completed.')
def validate_login_input(email, password, role):
    allowed_roles = [USER_ROLE, FACULTY_ROLE, MANAGER_ROLE]
    if email=='' or '@' not in email:
        is_valid=False
        message='Invalid email address.'
    elif len(password)<MIN_PASSWORD_LENGTH:
        is_valid=False
        message='Password must be at least 8 characters.'
    elif role not in allowed_roles:
        is_valid=False
        message='Unauthorized role.'
    else:
        is_valid=True
        message='Valid login input.'
    return is_valid,message
def test_valid_login():
    valid,msg = validate_login_input('mannyadebayo132@gmail.com','Validset', USER_ROLE)
    if valid and msg == 'Valid login input.':
        print('PASS: Valid login test')
    else:
        print(f'FAIL: Valid login test ({msg})')
def test_empty_password():
    valid,msg=validate_login_input('mannyadebayo132@gmail.com','',USER_ROLE)
    if not valid:
        print('PASS:Empty password rejected')
    else:
        print('FAIL:Empty password was accepted')
def test_invalid_email():
    valid,msg=validate_login_input('invalid email','Validset',USER_ROLE)
    if not valid:
        print('PASS:Invalid email rejected')
    else:
        print('FAIL:Invalid email was accepted')
def test_allowed_roles():
    roles_to_test = [USER_ROLE, FACULTY_ROLE, MANAGER_ROLE]
    all_passed=True
    for role in roles_to_test:
        valid,msg=validate_login_input('test@gmail.com','Validset',role)
        if not valid:
            all_passed=False
    if all_passed:
        print('PASS:All allowed roles accepted')
    else:
        print('FAIL:One or more valid roles failed')
def test_invalid_role():
    valid, msg = validate_login_input('test@gmail.com','Validset','Guest')
    if not valid and msg=='Unauthorized role.':
        print('PASS: Unauthorized role rejected')
    else:
        print('FAIL: Unauthorized role was accepted')
if __name__ == '__main__':
    main()
