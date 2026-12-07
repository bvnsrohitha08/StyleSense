import { useAuth } from '../hooks/useAuth.js';
import { NAV_DESTINATIONS } from '../utils/constants.js';
import FeaturePlaceholder from './FeaturePlaceholder.jsx';

function Dashboard() {
  const { user } = useAuth();
  const dest = NAV_DESTINATIONS.dashboard;
  const firstName = (user?.fullName || '').trim().split(/\s+/)[0];

  return (
    <FeaturePlaceholder
      eyebrow={firstName ? `Welcome back, ${firstName}` : 'Authenticated Home'}
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="This dashboard overview verifies your authenticated application shell. Personalized daily outfit highlights and wardrobe insights will arrive in a later phase."
    />
  );
}

export default Dashboard;
