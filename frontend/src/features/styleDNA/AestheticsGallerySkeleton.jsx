import Card from '../../components/common/Card.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';

function AestheticsGallerySkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading fashion aesthetics gallery"
      className="mx-auto w-full max-w-[1080px] space-y-6"
    >
      <Card surface="surface" padding="md" bordered className="space-y-4">
        <Skeleton width="160px" height="20px" />
        <Skeleton width="320px" height="36px" className="max-w-full" />
        <Skeleton variant="text" lines={2} className="max-w-[56ch]" />
      </Card>

      <div className="grid grid-cols-1 min-[375px]:grid-cols-2 lg:grid-cols-3 gap-3.5 sm:gap-5">
        {Array.from({ length: 6 }).map((_, index) => (
          <Skeleton key={index} variant="card" className="h-[320px]" />
        ))}
      </div>
    </div>
  );
}

export default AestheticsGallerySkeleton;
