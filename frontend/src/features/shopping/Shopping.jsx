import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function Shopping() {
  const dest = NAV_DESTINATIONS.shopping;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Curated shopping discovery and wardrobe-gap wishlists are planned for a later phase."
    />
  );
}

export default Shopping;
