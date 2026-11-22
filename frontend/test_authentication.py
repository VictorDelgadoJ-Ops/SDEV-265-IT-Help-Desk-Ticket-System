import unittest


USER_ROLE = "User"
TECHNICIAN_ROLE = "Technician"
MANAGER_ROLE = "Manager"
MIN_PASSWORD_LENGTH = 8


def validate_login_input(email, password, role):
    allowed_roles = {USER_ROLE, TECHNICIAN_ROLE, MANAGER_ROLE}
    if not isinstance(email, str) or email.count("@") != 1 or any(char.isspace() for char in email):
        return False, "Invalid email address."
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return False, "Password must be at least 8 characters."
    if role not in allowed_roles:
        return False, "Unauthorized role."
    return True, "Valid login input."


class AuthenticationValidationTests(unittest.TestCase):
    def test_valid_login(self):
        self.assertEqual(
            validate_login_input("test@example.com", "Validpass", USER_ROLE),
            (True, "Valid login input."),
        )

    def test_empty_password(self):
        valid, _message = validate_login_input(
            "test@example.com",
            "",
            USER_ROLE,
        )
        self.assertFalse(valid)

    def test_invalid_email(self):
        valid, message = validate_login_input(
            "invalid email",
            "Validpass",
            USER_ROLE,
        )
        self.assertFalse(valid)
        self.assertEqual(message, "Invalid email address.")

    def test_supported_roles(self):
        for role in (USER_ROLE, TECHNICIAN_ROLE, MANAGER_ROLE):
            with self.subTest(role=role):
                valid, message = validate_login_input(
                    "test@example.com",
                    "Validpass",
                    role,
                )
                self.assertTrue(valid)
                self.assertEqual(message, "Valid login input.")

    def test_unsupported_role(self):
        valid, message = validate_login_input(
            "test@example.com",
            "Validpass",
            "Guest",
        )
        self.assertFalse(valid)
        self.assertEqual(message, "Unauthorized role.")


if __name__ == "__main__":
    unittest.main()
