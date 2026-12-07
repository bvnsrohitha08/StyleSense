import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function OutfitRecommendation() {
  const dest = NAV_DESTINATIONS.recommendations;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Occasion-based outfit pairing and saved recommendation galleries are planned for a later phase."
    />
  );
}

export default OutfitRecommendation;
