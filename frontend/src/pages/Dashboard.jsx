import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bot,
  CalendarDays,
  Palette,
  Shirt,
  ShoppingBag,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import Badge from '../components/common/Badge.jsx';
import Card from '../components/common/Card.jsx';
import Loader from '../components/common/Loader.jsx';
import { useAuth } from '../hooks/useAuth.js';
import { listConversations } from '../features/assistant/assistantApi.js';
import { listCalendarEvents } from '../features/calendar/calendarApi.js';
import { listClosetItems } from '../features/closet/closetApi.js';
import { listRecommendations } from '../features/recommendations/recommendationApi.js';
import { listWishlistItems } from '../features/shopping/shoppingApi.js';
import { isMockApiMode } from '../services/api.js';

function Dashboard() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    closetCount: 0,
    outfitCount: 0,
    wishlistCount: 0,
    upcomingEvents: [],
    conversationCount: 0,
  });

  useEffect(() => {
    let active = true;

    async function loadDashboardSummary() {
      setLoading(true);
      const [closetRes, outfitsRes, wishlistRes, eventsRes, convRes] =
        await Promise.allSettled([
          listClosetItems({ limit: 100 }),
          listRecommendations({ limit: 50 }),
          listWishlistItems({ limit: 50 }),
          listCalendarEvents({ limit: 5 }),
          listConversations({ limit: 50 }),
        ]);

      if (!active) return;
      setStats({
        closetCount:
          closetRes.status === 'fulfilled' ? closetRes.value.items.length : 0,
        outfitCount:
          outfitsRes.status === 'fulfilled' ? outfitsRes.value.items.length : 0,
        wishlistCount:
          wishlistRes.status === 'fulfilled' ? wishlistRes.value.items.length : 0,
        upcomingEvents:
          eventsRes.status === 'fulfilled' ? eventsRes.value.items.slice(0, 3) : [],
        conversationCount:
          convRes.status === 'fulfilled' ? convRes.value.items.length : 0,
      });
      setLoading(false);
    }

    loadDashboardSummary();
    return () => {
      active = false;
    };
  }, []);

  const displayName = user?.name || user?.fullName || 'Stylist';
  const mockMode = isMockApiMode();

  const quickModules = [
    {
      to: '/style-dna',
      title: 'Style DNA',
      subtitle: 'Persona, colors, aesthetics & consent profile',
      Icon: Palette,
    },
    {
      to: '/preferences',
      title: 'Preferences',
      subtitle: 'Favorite brands, fabrics, fit & budget',
      Icon: SlidersHorizontal,
    },
    {
      to: '/closet',
      title: 'Digital Closet',
      subtitle: `${stats.closetCount} active garment(s) cataloged`,
      Icon: Shirt,
    },
    {
      to: '/recommendations',
      title: 'Outfits',
      subtitle: `${stats.outfitCount} outfit combination(s) ready`,
      Icon: Sparkles,
    },
    {
      to: '/assistant',
      title: 'AI Stylist',
      subtitle: `${stats.conversationCount} saved styling thread(s)`,
      Icon: Bot,
    },
    {
      to: '/shopping',
      title: 'Shopping',
      subtitle: `${stats.wishlistCount} wishlist item(s)`,
      Icon: ShoppingBag,
    },
    {
      to: '/calendar',
      title: 'Outfit Calendar',
      subtitle: `${stats.upcomingEvents.length} recent/upcoming plan(s)`,
      Icon: CalendarDays,
    },
  ];

  return (
    <div className="space-y-6">
      <Card elevated className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={mockMode ? 'warning' : 'success'}>
              {mockMode
                ? 'Development Mock API (:8001)'
                : 'Production Backend (:8000)'}
            </Badge>
          </div>
          <h1 className="mt-2 font-heading text-[length:var(--text-h2)] font-semibold text-[var(--color-text-primary)]">
            Welcome back, {displayName}
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Your wardrobe, Style DNA, outfit planner, and AI stylist workspace.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to="/assistant"
            className="inline-flex h-10 items-center gap-2 rounded-[var(--radius-btn)] bg-[var(--color-primary)] px-4 text-[length:var(--text-small)] font-semibold text-[var(--color-text-on-primary)]"
          >
            <Bot size={16} />
            <span>Ask AI Stylist</span>
          </Link>
          <Link
            to="/recommendations"
            className="inline-flex h-10 items-center gap-2 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-4 text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]"
          >
            <Sparkles size={16} />
            <span>Build Outfits</span>
          </Link>
        </div>
      </Card>

      {loading ? (
        <Loader mode="section" message="Syncing your StyleSense workspace..." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {quickModules.map(({ to, title, subtitle, Icon }) => (
              <Link key={to} to={to} className="group">
                <Card className="h-full transition-colors group-hover:border-[var(--color-primary)]">
                  <div className="flex items-start gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-input)] bg-[var(--color-accent)] text-[var(--color-primary)]">
                      <Icon size={18} />
                    </div>
                    <div>
                      <h2 className="font-heading text-[length:var(--text-h3)] font-semibold text-[var(--color-text-primary)]">
                        {title}
                      </h2>
                      <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                        {subtitle}
                      </p>
                    </div>
                  </div>
                </Card>
              </Link>
            ))}
          </div>

          <Card>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
                Scheduled Outfit Highlights
              </h2>
              <Link
                to="/calendar"
                className="text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] hover:underline"
              >
                Open Calendar
              </Link>
            </div>
            {stats.upcomingEvents.length === 0 ? (
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                No outfit events scheduled yet. Plan an upcoming look in Outfit Calendar.
              </p>
            ) : (
              <div className="space-y-2">
                {stats.upcomingEvents.map((ev) => (
                  <div
                    key={ev.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] px-3.5 py-2.5"
                  >
                    <div>
                      <p className="font-medium text-[var(--color-text-primary)]">
                        {ev.title}
                      </p>
                      <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        {ev.outfit?.name || 'Scheduled look'}
                      </p>
                    </div>
                    <Badge variant="neutral">{ev.event_date}</Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}

export default Dashboard;
