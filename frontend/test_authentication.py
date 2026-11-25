USER_ROLE = 'User'
TECHNICIAN_ROLE = 'Technician'
MANAGER_ROLE = 'Manager'
MIN_PASSWORD_LENGTH = 8

def validate_login_input(email, password, role):
    allowed_roles = [USER_ROLE, TECHNICIAN_ROLE, MANAGER_ROLE]

    if email == '' or '@' not in email:
        return False, 'Invalid email address.'
    elif len(password) < MIN_PASSWORD_LENGTH:
        return False, 'Password must be at least 8 characters.'
    elif role not in allowed_roles:
        return False, 'Unauthorized role.'
    else:
        return True, 'Valid login input.'

def test_valid_login():
    valid, msg = validate_login_input('test@gmail.com', 'Validset', USER_ROLE)
    assert valid is True
    assert msg == 'Valid login input.'

def test_empty_password():
    valid, msg = validate_login_input('test@gmail.com', '', USER_ROLE)
    assert valid is False

def test_invalid_email():
    valid, msg = validate_login_input('invalid email', 'Validset', USER_ROLE)
    assert valid is False

def test_allowed_roles():
    for role in [USER_ROLE, TECHNICIAN_ROLE, MANAGER_ROLE]:
        valid, _ = validate_login_input('test@gmail.com', 'Validset', role)
        assert valid is True

def test_invalid_role():
    valid, msg = validate_login_input('test@gmail.com', 'Validset', 'Guest')
    assert valid is False
    assert msg == 'Unauthorized role.'
