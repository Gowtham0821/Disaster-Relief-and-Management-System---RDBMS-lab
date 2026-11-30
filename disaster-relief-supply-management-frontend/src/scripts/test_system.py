"""Isolated smoke tests; does not modify the project's normal database."""
import tempfile, os, unittest
from disaster_relief.core.database import DatabaseManager

class SystemTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=DatabaseManager(os.path.join(self.tmp.name,'test.db'))
    def tearDown(self): self.tmp.cleanup()
    def test_admin_login(self):
        self.assertEqual(self.db.authenticate_user('admin@disaster-relief.com','admin123')['role'],'admin')
    def test_register_user_request(self):
        self.assertTrue(self.db.register('user','victim1','v@example.com','secret','Coimbatore','9999999999',emergency_type='Flood'))
        user=self.db.authenticate_user('v@example.com','secret'); self.assertEqual(user['role'],'user')
        rid=self.db.create_emergency_request(user['id'],'Water','Need drinking water','High','Coimbatore','9999999999')
        self.assertEqual(len(self.db.get_user_emergency_requests(user['id'])),1)
        self.assertEqual(self.db.get_emergency_requests()[0]['id'],rid)
    def test_volunteer_assignment_and_inventory(self):
        self.db.register('user','victim','victim@example.com','pw','Area','111')
        self.db.register('volunteer','helper','helper@example.com','pw','Area','222',skills='Medical',availability='Weekends')
        user=self.db.authenticate_user('victim@example.com','pw'); vol=self.db.authenticate_user('helper@example.com','pw')
        rid=self.db.create_emergency_request(user['id'],'Medical','First aid','Critical','Area','111')
        self.assertTrue(self.db.assign_request_to_volunteer(rid,vol['id']))
        self.assertEqual(self.db.get_volunteer_assignments(vol['id'])[0]['status'],'Assigned')
        self.db.add_inventory_item('Water','Hydration',20,'bottles','Warehouse')
        self.assertEqual(self.db.get_inventory()[0]['quantity'],20)

if __name__=='__main__': unittest.main(verbosity=2)
