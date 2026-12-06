import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function Preferences() {
  const dest = NAV_DESTINATIONS.preferences;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Brand, fabric, comfort, and budget preference controls will be implemented in a later phase."
    />
  );
}

export default Preferences;
