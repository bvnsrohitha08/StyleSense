import { Link } from 'react-router-dom';

function NotFound() {
  return (
    <main
      className="container-app flex items-center justify-center"
      style={{
        minHeight: '100vh',
        paddingBlock: 'var(--space-12)',
      }}
    >
      <section
        aria-labelledby="not-found-heading"
        style={{
          width: '100%',
          maxWidth: '520px',
          backgroundColor: 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          borderRadius: 'var(--radius-card)',
          padding: 'var(--space-8)',
          boxShadow: 'var(--shadow-sm)',
          textAlign: 'center',
        }}
      >
        <p
          style={{
            fontSize: 'var(--text-caption)',
            fontWeight: 600,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
            color: 'var(--color-text-secondary)',
            marginBottom: 'var(--space-2)',
          }}
        >
          StyleSense · 404
        </p>

        <h1
          id="not-found-heading"
          style={{
            fontFamily: 'var(--font-heading)',
            fontSize: 'var(--text-h1)',
            marginBottom: 'var(--space-3)',
          }}
        >
          Page Not Found
        </h1>

        <p
          style={{
            fontSize: 'var(--text-body)',
            color: 'var(--color-text-secondary)',
            marginBottom: 'var(--space-6)',
          }}
        >
          The requested route is not available in the Phase 01 foundation
          preview.
        </p>

        <Link
          to="/"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '44px',
            padding: '10px 22px',
            borderRadius: 'var(--radius-btn)',
            backgroundColor: 'var(--color-primary)',
            color: 'var(--color-text-on-primary)',
            fontSize: 'var(--text-small)',
            fontWeight: 500,
            textDecoration: 'none',
          }}
        >
          Return to Foundation Preview
        </Link>
      </section>
    </main>
  );
}

export default NotFound;
