import FeaturePlaceholder from '../../pages/FeaturePlaceholder.jsx';
import { NAV_DESTINATIONS } from '../../utils/constants.js';

function OutfitCalendar() {
  const dest = NAV_DESTINATIONS.calendar;
  return (
    <FeaturePlaceholder
      title={dest.title}
      description={dest.description}
      icon={dest.icon}
      routePath={dest.path}
      plannedNote="Calendar outfit scheduling and seasonal look planning are planned for a later phase."
    />
  );
}

export default OutfitCalendar;
