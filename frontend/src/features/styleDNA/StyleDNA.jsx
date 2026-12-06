import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function StyleDNA() {
  const dest = NAV_DESTINATIONS.styleDNA;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Interactive style assessments, aesthetic profiling, and color harmony setup are planned for a later phase."
    />
  );
}

export default StyleDNA;
