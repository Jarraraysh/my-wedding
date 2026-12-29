"""Limite ai tentativi e durata dell'accesso admin."""
import unittest
from unittest import mock

from web import security


class LoginLimiter(unittest.TestCase):
    def test_blocks_only_the_ip_that_failed_and_only_for_a_while(self):
        limiter = security.LoginLimiter()
        for _ in range(security.MAX_ATTEMPTS):
            self.assertFalse(limiter.blocked("1.1.1.1"))
            limiter.failed("1.1.1.1")
        self.assertTrue(limiter.blocked("1.1.1.1"))
        self.assertFalse(limiter.blocked("2.2.2.2"))
        later = security.time.time() + security.ATTEMPTS_SECONDS + 1
        with mock.patch.object(security.time, "time", return_value=later):
            self.assertFalse(limiter.blocked("1.1.1.1"))

    def test_success_clears_failures(self):
        limiter = security.LoginLimiter()
        for _ in range(security.MAX_ATTEMPTS - 1):
            limiter.failed("1.1.1.1")
        limiter.succeeded("1.1.1.1")
        limiter.failed("1.1.1.1")
        self.assertFalse(limiter.blocked("1.1.1.1"))


class AdminSession(unittest.TestCase):
    def test_valid_until_it_expires(self):
        session = security.new_admin_session()
        self.assertTrue(security.is_admin_session(session))
        later = security.time.time() + security.ADMIN_SECONDS + 1
        with mock.patch.object(security.time, "time", return_value=later):
            self.assertFalse(security.is_admin_session(session))

    def test_cannot_be_forged_or_extended(self):
        expires, _, signature = security.new_admin_session().partition(".")
        for value in ("", ".", expires, f"{int(expires) + 3600}.{signature}", f"{expires}.falso", "².x", "9999999999.é", "9" * 5000 + ".x"):
            self.assertFalse(security.is_admin_session(value), value)

    def test_changing_the_password_ends_every_session(self):
        session = security.new_admin_session()
        with mock.patch.object(security.config, "ADMIN_PASSWORD", "un'altra"):
            self.assertFalse(security.is_admin_session(session))
