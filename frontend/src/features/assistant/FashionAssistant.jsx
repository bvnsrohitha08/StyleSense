import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function FashionAssistant() {
  const dest = NAV_DESTINATIONS.assistant;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Conversational multimodal styling guidance and visual outfit feedback are planned for a later phase."
    />
  );
}

export default FashionAssistant;
