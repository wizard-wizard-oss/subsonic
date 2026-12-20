import unittest
from unittest.mock import Mock

from pimedia.webapp.acoustic.worker_access import AcousticWorkerAccess
from pimedia.webapp.acoustic.entities import ContributionTotals, Contributor
from pimedia.webapp.controllers.base import Guard, get, post
from pimedia.webapp.errors import Unauthorized, MissingRight


class WorkerAccessTest(unittest.TestCase):
    def test_key_only_authenticates_acoustic_routes_as_the_configured_user(self):
        accounts, users = Mock(), Mock()
        accounts.user_for.return_value = None
        user = users.by_name.return_value
        user.can.return_value = True
        key = 'a' * 64
        access = AcousticWorkerAccess(users, 'Thomas', key)
        guard = Guard(accounts, users, access)
        request = Mock()
        request.header.side_effect = lambda name: {'X-Pimedia-Acoustic-Key': key, 'X-Requested-With': 'pmw'}.get(name, '')
        request.json_body.return_value = {}
        handler = Mock()
        guard.wrap(post('/api/acoustic/v4/next', handler, right='stream', worker=True))(request)
        handler.assert_called_once_with(request, user, {})
        users.by_name.assert_called_with('Thomas')
        with self.assertRaises(Unauthorized):
            guard.wrap(get('/api/me', handler))(request)
        user.can.return_value = False
        with self.assertRaises(MissingRight):
            guard.wrap(get('/api/acoustic/audio', handler, right='stream', worker=True))(request)
        self.assertEqual(len(access.device_id), 32)
        self.assertIsNone(access.authenticate('bad'))
        self.assertIsNone(AcousticWorkerAccess(users, 'Thomas', '').authenticate(''))

    def test_server_contribution_is_labelled_separately(self):
        from pimedia.webapp.acoustic.service import AcousticAnalysis
        repo = Mock()
        repo.contributors.return_value = (ContributionTotals(2, 1, 3, 0), [Contributor('b'*32, 0, 2), Contributor('a'*32, 1, 1)])
        analysis = AcousticAnalysis(repo, Mock(), Mock(), server_device='b'*32)
        devices = analysis.contributors(0).to_api()['devices']
        self.assertTrue(devices[0]['server'])
        self.assertFalse(devices[1]['server'])
