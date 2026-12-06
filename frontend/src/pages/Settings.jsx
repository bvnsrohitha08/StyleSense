import FeaturePlaceholder from './FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../utils/constants.js';

function Settings() {
  const dest = NAV_DESTINATIONS.settings;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Notification, session security, and account application preferences are planned for a later phase."
    />
  );
}

export default Settings;
