import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function Closet() {
  const dest = NAV_DESTINATIONS.closet;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Garment upload, categorization, tagging, and wardrobe management tools are planned for a later phase."
    />
  );
}

export default Closet;
