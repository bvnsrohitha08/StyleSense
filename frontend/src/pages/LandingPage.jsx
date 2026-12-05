import { useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Info,
  Layers,
  Palette,
  Sparkles,
  Type,
} from 'lucide-react';
import { API_BASE_URL } from '../services/api.js';

const COLOR_SWATCHES = [
  {
    name: 'Background',
    token: '--color-bg',
    hex: '#F5F2E9',
    bgVar: 'var(--color-bg)',
    textVar: 'var(--color-text-primary)',
    role: 'Primary editorial canvas',
  },
  {
    name: 'Surface',
    token: '--color-surface',
    hex: '#FFFDF8',
    bgVar: 'var(--color-surface)',
    textVar: 'var(--color-text-primary)',
    role: 'Cards, panels & forms',
  },
  {
    name: 'Elevated Surface',
    token: '--color-surface-elevated',
    hex: '#FFFFFF',
    bgVar: 'var(--color-surface-elevated)',
    textVar: 'var(--color-text-primary)',
    role: 'Popovers, modals & overlays',
  },
  {
    name: 'Primary',
    token: '--color-primary',
    hex: '#586B4D',
    bgVar: 'var(--color-primary)',
    textVar: 'var(--color-text-on-primary)',
    role: 'Primary actions & focus',
  },
  {
    name: 'Primary Hover',
    token: '--color-primary-hover',
    hex: '#485B3E',
    bgVar: 'var(--color-primary-hover)',
    textVar: 'var(--color-text-on-primary)',
    role: 'Interactive hover state',
  },
  {
    name: 'Secondary',
    token: '--color-secondary',
    hex: '#A3B18A',
    bgVar: 'var(--color-secondary)',
    textVar: 'var(--color-text-on-secondary)',
    role: 'Secondary accents & tags',
  },
  {
    name: 'Accent',
    token: '--color-accent',
    hex: '#D8DFC9',
    bgVar: 'var(--color-accent)',
    textVar: 'var(--color-text-on-accent)',
    role: 'Soft highlights & selection',
  },
  {
    name: 'Primary Text',
    token: '--color-text-primary',
    hex: '#30382D',
    bgVar: 'var(--color-text-primary)',
    textVar: 'var(--color-text-on-primary)',
    role: 'Headings & body copy',
  },
  {
    name: 'Secondary Text',
    token: '--color-text-secondary',
    hex: '#687064',
    bgVar: 'var(--color-text-secondary)',
    textVar: 'var(--color-text-on-primary)',
    role: 'Captions & metadata',
  },
  {
    name: 'Border',
    token: '--color-border',
    hex: '#E0E3D9',
    bgVar: 'var(--color-border)',
    textVar: 'var(--color-text-primary)',
    role: 'Hairlines & card dividers',
  },
  {
    name: 'Text on Primary',
    token: '--color-text-on-primary',
    hex: '#FFFFFF',
    bgVar: 'var(--color-text-on-primary)',
    textVar: 'var(--color-text-primary)',
    role: 'Readable label on olive',
  },
];

const STATUS_TOKENS = [
  {
    label: 'Success',
    hex: '#3F7652',
    message: 'Style profile palette tokens verified for contrast.',
    colorVar: 'var(--color-success)',
    bgVar: 'var(--color-success-bg)',
    borderVar: 'var(--color-success-border)',
    Icon: CheckCircle2,
  },
  {
    label: 'Warning',
    hex: '#946321',
    message: 'Use sage accents as surfaces or borders, not small text.',
    colorVar: 'var(--color-warning)',
    bgVar: 'var(--color-warning-bg)',
    borderVar: 'var(--color-warning-border)',
    Icon: AlertTriangle,
  },
  {
    label: 'Error',
    hex: '#B34D4D',
    message: 'Reserved for form validation and actionable errors.',
    colorVar: 'var(--color-error)',
    bgVar: 'var(--color-error-bg)',
    borderVar: 'var(--color-error-border)',
    Icon: AlertCircle,
  },
  {
    label: 'Information',
    hex: '#426C87',
    message: 'API client initialized without active network calls.',
    colorVar: 'var(--color-info)',
    bgVar: 'var(--color-info-bg)',
    borderVar: 'var(--color-info-border)',
    Icon: Info,
  },
];

const SPACING_STEPS = [
  { label: '1 · 4px', token: '--space-1', width: '4px' },
  { label: '2 · 8px', token: '--space-2', width: '8px' },
  { label: '3 · 12px', token: '--space-3', width: '12px' },
  { label: '4 · 16px', token: '--space-4', width: '16px' },
  { label: '6 · 24px', token: '--space-6', width: '24px' },
  { label: '8 · 32px', token: '--space-8', width: '32px' },
  { label: '12 · 48px', token: '--space-12', width: '48px' },
  { label: '16 · 64px', token: '--space-16', width: '64px' },
];

const FOUNDATION_STATUS = [
  { label: 'Design System', value: 'Earthy Minimalist · Light-Only' },
  { label: 'Typography', value: 'DM Serif Display & DM Sans' },
  { label: 'Routing', value: 'Root (/) & Fallback (*) Active' },
  { label: 'API Client Base URL', value: API_BASE_URL },
];

function LandingPage() {
  const [sampleName, setSampleName] = useState('');
  const [sampleNote, setSampleNote] = useState('');
  const [hoveredBtn, setHoveredBtn] = useState(null);

  return (
    <div
      style={{
        minHeight: '100vh',
        backgroundColor: 'var(--color-bg)',
        color: 'var(--color-text-primary)',
      }}
    >
      {/* Minimal Phase 01 Top Bar */}
      <header
        style={{
          borderBottom: '1px solid var(--color-border)',
          backgroundColor: 'var(--color-surface)',
          position: 'sticky',
          top: 0,
          zIndex: 'var(--z-sticky)',
        }}
      >
        <div
          className="container-app flex flex-wrap items-center justify-between gap-3"
          style={{ minHeight: 'var(--nav-height-mobile)', paddingBlock: 'var(--space-3)' }}
        >
          <div className="flex items-center gap-3 min-w-0">
            <span
              aria-hidden="true"
              className="inline-flex items-center justify-center shrink-0"
              style={{
                width: '36px',
                height: '36px',
                borderRadius: 'var(--radius-btn)',
                backgroundColor: 'var(--color-primary)',
                color: 'var(--color-text-on-primary)',
                fontFamily: 'var(--font-heading)',
                fontSize: '1.25rem',
              }}
            >
              S
            </span>
            <span
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: '1.5rem',
                lineHeight: 1.1,
                color: 'var(--color-text-primary)',
                letterSpacing: '-0.01em',
              }}
            >
              StyleSense
            </span>
          </div>

          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 'var(--space-2)',
              padding: '6px 12px',
              borderRadius: 'var(--radius-sm)',
              backgroundColor: 'var(--color-accent)',
              color: 'var(--color-text-on-accent)',
              border: '1px solid var(--color-border-strong)',
              fontSize: 'var(--text-caption)',
              fontWeight: 600,
              letterSpacing: '0.04em',
              textTransform: 'uppercase',
            }}
          >
            <Sparkles size={14} aria-hidden="true" />
            Phase 01 Foundation
          </span>
        </div>
      </header>

      <main className="container-app" style={{ paddingBlock: 'var(--space-10)' }}>
        {/* Editorial Hero / Brand Identity */}
        <section
          aria-labelledby="hero-heading"
          style={{
            backgroundColor: 'var(--color-surface)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-card)',
            padding: 'clamp(1.5rem, 4vw, 3.5rem)',
            boxShadow: 'var(--shadow-sm)',
            marginBottom: 'var(--space-10)',
          }}
        >
          <p
            style={{
              fontSize: 'var(--text-small)',
              color: 'var(--color-text-secondary)',
              fontWeight: 500,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              marginBottom: 'var(--space-3)',
            }}
          >
            Global Design System &amp; Frontend Architecture Preview
          </p>

          <h1
            id="hero-heading"
            style={{
              fontFamily: 'var(--font-heading)',
              fontSize: 'var(--text-display)',
              lineHeight: 'var(--leading-display)',
              color: 'var(--color-text-primary)',
              marginBottom: 'var(--space-4)',
              maxWidth: '18ch',
            }}
          >
            Discover your style. Define your confidence.
          </h1>

          <p
            style={{
              fontSize: 'var(--text-body)',
              color: 'var(--color-text-secondary)',
              maxWidth: '62ch',
              marginBottom: 'var(--space-6)',
            }}
          >
            StyleSense establishes an earthy minimalist, permanently light-mode
            editorial foundation for personalized fashion discovery, wardrobe
            curation, and AI-guided styling workflows.
          </p>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onMouseEnter={() => setHoveredBtn('hero-primary')}
              onMouseLeave={() => setHoveredBtn(null)}
              style={{
                minHeight: '44px',
                padding: '10px 20px',
                borderRadius: 'var(--radius-btn)',
                border: '1px solid transparent',
                backgroundColor:
                  hoveredBtn === 'hero-primary'
                    ? 'var(--color-primary-hover)'
                    : 'var(--color-primary)',
                color: 'var(--color-text-on-primary)',
                fontWeight: 500,
                fontSize: 'var(--text-small)',
                cursor: 'pointer',
                transition:
                  'background-color var(--duration-normal) var(--ease-default)',
              }}
            >
              Primary Editorial Action
            </button>

            <button
              type="button"
              onMouseEnter={() => setHoveredBtn('hero-outline')}
              onMouseLeave={() => setHoveredBtn(null)}
              style={{
                minHeight: '44px',
                padding: '10px 20px',
                borderRadius: 'var(--radius-btn)',
                border: '1px solid var(--color-border-strong)',
                backgroundColor:
                  hoveredBtn === 'hero-outline'
                    ? 'var(--color-accent-subtle)'
                    : 'var(--color-surface-elevated)',
                color: 'var(--color-text-primary)',
                fontWeight: 500,
                fontSize: 'var(--text-small)',
                cursor: 'pointer',
                transition:
                  'background-color var(--duration-normal) var(--ease-default)',
              }}
            >
              Secondary Outline Sample
            </button>
          </div>
        </section>

        {/* Colour Palette Swatches */}
        <section
          aria-labelledby="palette-heading"
          style={{ marginBottom: 'var(--space-12)' }}
        >
          <div className="flex items-center gap-2" style={{ marginBottom: 'var(--space-2)' }}>
            <Palette size={18} aria-hidden="true" style={{ color: 'var(--color-primary)' }} />
            <h2
              id="palette-heading"
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-h2)',
              }}
            >
              Approved Colour Palette
            </h2>
          </div>
          <p
            style={{
              fontSize: 'var(--text-small)',
              color: 'var(--color-text-secondary)',
              marginBottom: 'var(--space-6)',
            }}
          >
            Earthy Minimalist Option C tokens locked to permanent light mode.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {COLOR_SWATCHES.map((swatch) => (
              <article
                key={swatch.token}
                className="min-w-0"
                style={{
                  backgroundColor: 'var(--color-surface-elevated)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-card)',
                  overflow: 'hidden',
                  boxShadow: 'var(--shadow-xs)',
                }}
              >
                <div
                  style={{
                    height: '76px',
                    backgroundColor: swatch.bgVar,
                    color: swatch.textVar,
                    borderBottom: '1px solid var(--color-border)',
                    padding: 'var(--space-3) var(--space-4)',
                    display: 'flex',
                    alignItems: 'flex-end',
                    justifyContent: 'space-between',
                  }}
                >
                  <span
                    style={{
                      fontSize: 'var(--text-caption)',
                      fontWeight: 600,
                      letterSpacing: '0.03em',
                    }}
                  >
                    {swatch.hex}
                  </span>
                </div>
                <div style={{ padding: 'var(--space-4)' }}>
                  <h3
                    style={{
                      fontFamily: 'var(--font-body)',
                      fontSize: 'var(--text-body)',
                      fontWeight: 600,
                      marginBottom: 'var(--space-1)',
                    }}
                  >
                    {swatch.name}
                  </h3>
                  <p
                    style={{
                      fontSize: 'var(--text-caption)',
                      color: 'var(--color-text-secondary)',
                      marginBottom: 'var(--space-1)',
                      wordBreak: 'break-word',
                    }}
                  >
                    <code>{swatch.token}</code>
                  </p>
                  <p
                    style={{
                      fontSize: 'var(--text-small)',
                      color: 'var(--color-text-secondary)',
                    }}
                  >
                    {swatch.role}
                  </p>
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* Typography Specimens */}
        <section
          aria-labelledby="typography-heading"
          className="grid grid-cols-1 lg:grid-cols-2 gap-6"
          style={{ marginBottom: 'var(--space-12)' }}
        >
          <article
            className="min-w-0"
            style={{
              backgroundColor: 'var(--color-surface)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-card)',
              padding: 'var(--space-6)',
              boxShadow: 'var(--shadow-xs)',
            }}
          >
            <div className="flex items-center gap-2" style={{ marginBottom: 'var(--space-4)' }}>
              <Type size={18} aria-hidden="true" style={{ color: 'var(--color-primary)' }} />
              <h2
                id="typography-heading"
                style={{
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-h2)',
                }}
              >
                Editorial Headings
              </h2>
            </div>

            <div className="flex flex-col gap-4">
              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-3)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  Display · DM Serif Display (36–64px)
                </span>
                <p
                  style={{
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-display)',
                    lineHeight: 'var(--leading-display)',
                  }}
                >
                  Curated Wardrobe
                </p>
              </div>

              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-3)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  H1 · DM Serif Display (30–48px)
                </span>
                <p style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h1)', lineHeight: 'var(--leading-heading)' }}>
                  Seasonal Capsule Edit
                </p>
              </div>

              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-3)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  H2 · DM Serif Display (24–36px)
                </span>
                <p style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h2)', lineHeight: 'var(--leading-heading)' }}>
                  Balanced Proportions &amp; Palette
                </p>
              </div>

              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-3)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  H3 · DM Serif Display (20–26px)
                </span>
                <p style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h3)', lineHeight: 'var(--leading-heading)' }}>
                  Natural Linen &amp; Tailored Layers
                </p>
              </div>

              <div>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  H4 · DM Serif Display (18–20px)
                </span>
                <p style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h4)', lineHeight: 'var(--leading-heading)' }}>
                  Effortless Everyday Silhouettes
                </p>
              </div>
            </div>
          </article>

          <article
            className="min-w-0"
            style={{
              backgroundColor: 'var(--color-surface)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-card)',
              padding: 'var(--space-6)',
              boxShadow: 'var(--shadow-xs)',
            }}
          >
            <h2
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-h2)',
                marginBottom: 'var(--space-4)',
              }}
            >
              Interface &amp; Body Scale
            </h2>

            <div className="flex flex-col gap-5">
              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-4)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  Body · DM Sans (16px / 1.6 line-height)
                </span>
                <p style={{ fontSize: 'var(--text-body)', marginTop: 'var(--space-1)' }}>
                  Thoughtful garment pairings balance comfort, fabric drape, and
                  undertone harmony across changing occasions without visual
                  clutter.
                </p>
              </div>

              <div style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 'var(--space-4)' }}>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  Small Body · DM Sans (14px)
                </span>
                <p
                  style={{
                    fontSize: 'var(--text-small)',
                    color: 'var(--color-text-secondary)',
                    marginTop: 'var(--space-1)',
                  }}
                >
                  Used for helper guidance, navigation labels, filters, and
                  supporting editorial notes.
                </p>
              </div>

              <div>
                <span style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                  Caption · DM Sans (12px)
                </span>
                <p
                  style={{
                    fontSize: 'var(--text-caption)',
                    color: 'var(--color-text-secondary)',
                    marginTop: 'var(--space-1)',
                    letterSpacing: '0.02em',
                  }}
                >
                  TOKEN METADATA · ACCESSIBLE CONTRAST VERIFIED · LIGHT MODE ONLY
                </p>
              </div>
            </div>
          </article>
        </section>

        {/* Interactive Controls & Form Samples */}
        <section
          aria-labelledby="controls-heading"
          className="grid grid-cols-1 lg:grid-cols-2 gap-6"
          style={{ marginBottom: 'var(--space-12)' }}
        >
          {/* Button Samples */}
          <article
            className="min-w-0"
            style={{
              backgroundColor: 'var(--color-surface-elevated)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-card)',
              padding: 'var(--space-6)',
              boxShadow: 'var(--shadow-xs)',
            }}
          >
            <h2
              id="controls-heading"
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-h2)',
                marginBottom: 'var(--space-2)',
              }}
            >
              Button Style Samples
            </h2>
            <p
              style={{
                fontSize: 'var(--text-small)',
                color: 'var(--color-text-secondary)',
                marginBottom: 'var(--space-6)',
              }}
            >
              10px radius, 44px minimum touch height, and accessible focus rings.
            </p>

            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onMouseEnter={() => setHoveredBtn('sample-primary')}
                onMouseLeave={() => setHoveredBtn(null)}
                style={{
                  minHeight: '44px',
                  padding: '10px 18px',
                  borderRadius: 'var(--radius-btn)',
                  border: '1px solid transparent',
                  backgroundColor:
                    hoveredBtn === 'sample-primary'
                      ? 'var(--color-primary-hover)'
                      : 'var(--color-primary)',
                  color: 'var(--color-text-on-primary)',
                  fontSize: 'var(--text-small)',
                  fontWeight: 500,
                  cursor: 'pointer',
                }}
              >
                Primary Button
              </button>

              <button
                type="button"
                onMouseEnter={() => setHoveredBtn('sample-secondary')}
                onMouseLeave={() => setHoveredBtn(null)}
                style={{
                  minHeight: '44px',
                  padding: '10px 18px',
                  borderRadius: 'var(--radius-btn)',
                  border: '1px solid var(--color-border-strong)',
                  backgroundColor:
                    hoveredBtn === 'sample-secondary'
                      ? 'var(--color-secondary-hover)'
                      : 'var(--color-secondary)',
                  color: 'var(--color-text-on-secondary)',
                  fontSize: 'var(--text-small)',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Secondary Button
              </button>

              <button
                type="button"
                onMouseEnter={() => setHoveredBtn('sample-outline')}
                onMouseLeave={() => setHoveredBtn(null)}
                style={{
                  minHeight: '44px',
                  padding: '10px 18px',
                  borderRadius: 'var(--radius-btn)',
                  border: '1px solid var(--color-primary)',
                  backgroundColor:
                    hoveredBtn === 'sample-outline'
                      ? 'var(--color-accent-subtle)'
                      : 'transparent',
                  color: 'var(--color-primary)',
                  fontSize: 'var(--text-small)',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Outline Button
              </button>
            </div>
          </article>

          {/* Input Field Samples */}
          <article
            className="min-w-0"
            style={{
              backgroundColor: 'var(--color-surface-elevated)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-card)',
              padding: 'var(--space-6)',
              boxShadow: 'var(--shadow-xs)',
            }}
          >
            <h2
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-h2)',
                marginBottom: 'var(--space-2)',
              }}
            >
              Input Field Samples
            </h2>
            <p
              style={{
                fontSize: 'var(--text-small)',
                color: 'var(--color-text-secondary)',
                marginBottom: 'var(--space-6)',
              }}
            >
              Native inputs styled with surface tokens and explicit labels.
            </p>

            <div className="flex flex-col gap-4">
              <div>
                <label
                  htmlFor="sample-style-input"
                  style={{
                    display: 'block',
                    fontSize: 'var(--text-small)',
                    fontWeight: 500,
                    marginBottom: 'var(--space-2)',
                  }}
                >
                  Aesthetic Keyword
                </label>
                <input
                  id="sample-style-input"
                  type="text"
                  value={sampleName}
                  onChange={(e) => setSampleName(e.target.value)}
                  placeholder="e.g., Quiet Luxury, Soft Tailoring"
                  style={{
                    width: '100%',
                    minHeight: '44px',
                    padding: '10px 14px',
                    borderRadius: 'var(--radius-input)',
                    border: '1px solid var(--color-border-strong)',
                    backgroundColor: 'var(--color-surface)',
                    color: 'var(--color-text-primary)',
                    fontSize: 'var(--text-small)',
                  }}
                />
              </div>

              <div>
                <label
                  htmlFor="sample-notes-input"
                  style={{
                    display: 'block',
                    fontSize: 'var(--text-small)',
                    fontWeight: 500,
                    marginBottom: 'var(--space-2)',
                  }}
                >
                  Comfort &amp; Fit Note
                </label>
                <input
                  id="sample-notes-input"
                  type="text"
                  value={sampleNote}
                  onChange={(e) => setSampleNote(e.target.value)}
                  placeholder="Breathable natural fibres, relaxed shoulder"
                  style={{
                    width: '100%',
                    minHeight: '44px',
                    padding: '10px 14px',
                    borderRadius: 'var(--radius-input)',
                    border: '1px solid var(--color-border)',
                    backgroundColor: 'var(--color-surface-elevated)',
                    color: 'var(--color-text-primary)',
                    fontSize: 'var(--text-small)',
                  }}
                />
              </div>
            </div>
          </article>
        </section>

        {/* Surface Hierarchy & Status Samples */}
        <section
          aria-labelledby="surfaces-heading"
          style={{ marginBottom: 'var(--space-12)' }}
        >
          <div className="flex items-center gap-2" style={{ marginBottom: 'var(--space-4)' }}>
            <Layers size={18} aria-hidden="true" style={{ color: 'var(--color-primary)' }} />
            <h2
              id="surfaces-heading"
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-h2)',
              }}
            >
              Cards, Surfaces &amp; Semantic Statuses
            </h2>
          </div>

          <div
            className="grid grid-cols-1 md:grid-cols-3 gap-4"
            style={{ marginBottom: 'var(--space-6)' }}
          >
            <div
              className="min-w-0"
              style={{
                backgroundColor: 'var(--color-bg)',
                border: '1px solid var(--color-border-strong)',
                borderRadius: 'var(--radius-card)',
                padding: 'var(--space-5)',
              }}
            >
              <h3 style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h4)', marginBottom: 'var(--space-2)' }}>
                Canvas Layer
              </h3>
              <p style={{ fontSize: 'var(--text-small)', color: 'var(--color-text-secondary)' }}>
                Warm ivory page backdrop (`--color-bg`) providing generous visual
                breathing room.
              </p>
            </div>

            <div
              className="min-w-0"
              style={{
                backgroundColor: 'var(--color-surface)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-card)',
                padding: 'var(--space-5)',
                boxShadow: 'var(--shadow-sm)',
              }}
            >
              <h3 style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h4)', marginBottom: 'var(--space-2)' }}>
                Surface Card
              </h3>
              <p style={{ fontSize: 'var(--text-small)', color: 'var(--color-text-secondary)' }}>
                Soft off-white card (`--color-surface`) for editorial modules and
                discovery tiles.
              </p>
            </div>

            <div
              className="min-w-0"
              style={{
                backgroundColor: 'var(--color-surface-elevated)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-card)',
                padding: 'var(--space-5)',
                boxShadow: 'var(--shadow-md)',
              }}
            >
              <h3 style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-h4)', marginBottom: 'var(--space-2)' }}>
                Elevated Surface
              </h3>
              <p style={{ fontSize: 'var(--text-small)', color: 'var(--color-text-secondary)' }}>
                Crisp white elevation (`--color-surface-elevated`) for focused
                panels and dialogs.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {STATUS_TOKENS.map((item) => {
              const IconComponent = item.Icon;
              return (
                <div
                  key={item.label}
                  className="min-w-0"
                  style={{
                    backgroundColor: item.bgVar,
                    border: `1px solid ${item.borderVar}`,
                    borderRadius: 'var(--radius-card)',
                    padding: 'var(--space-4)',
                  }}
                >
                  <div
                    className="flex items-center gap-2"
                    style={{
                      color: item.colorVar,
                      fontWeight: 600,
                      fontSize: 'var(--text-small)',
                      marginBottom: 'var(--space-2)',
                    }}
                  >
                    <IconComponent size={16} aria-hidden="true" />
                    <span>{item.label}</span>
                    <span style={{ marginLeft: 'auto', fontSize: 'var(--text-caption)' }}>
                      {item.hex}
                    </span>
                  </div>
                  <p style={{ fontSize: 'var(--text-small)', color: 'var(--color-text-primary)' }}>
                    {item.message}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Responsive Grid & Spacing Scale */}
        <section
          aria-labelledby="spacing-heading"
          style={{
            backgroundColor: 'var(--color-surface)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-card)',
            padding: 'var(--space-6)',
            marginBottom: 'var(--space-12)',
          }}
        >
          <h2
            id="spacing-heading"
            style={{
              fontFamily: 'var(--font-heading)',
              fontSize: 'var(--text-h2)',
              marginBottom: 'var(--space-2)',
            }}
          >
            Responsive Grid &amp; 4px Spacing Scale
          </h2>
          <p
            style={{
              fontSize: 'var(--text-small)',
              color: 'var(--color-text-secondary)',
              marginBottom: 'var(--space-6)',
            }}
          >
            Mobile-first columns (1 → 2 → 4) inside a 1440px max-width container.
          </p>

          <div
            className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"
            style={{ marginBottom: 'var(--space-6)' }}
          >
            {SPACING_STEPS.map((step) => (
              <div
                key={step.token}
                className="min-w-0"
                style={{
                  backgroundColor: 'var(--color-surface-elevated)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-input)',
                  padding: 'var(--space-3) var(--space-4)',
                }}
              >
                <div
                  className="flex items-center justify-between gap-2"
                  style={{ marginBottom: 'var(--space-2)' }}
                >
                  <span style={{ fontSize: 'var(--text-small)', fontWeight: 600 }}>
                    {step.label}
                  </span>
                  <code style={{ fontSize: 'var(--text-caption)', color: 'var(--color-text-secondary)' }}>
                    {step.token}
                  </code>
                </div>
                <div
                  aria-hidden="true"
                  style={{
                    height: '8px',
                    width: step.width,
                    maxWidth: '100%',
                    borderRadius: 'var(--radius-sm)',
                    backgroundColor: 'var(--color-primary)',
                  }}
                />
              </div>
            ))}
          </div>
        </section>

        {/* Foundation Status Summary */}
        <section
          aria-labelledby="status-heading"
          style={{
            backgroundColor: 'var(--color-surface-elevated)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-card)',
            padding: 'var(--space-6)',
          }}
        >
          <h2
            id="status-heading"
            style={{
              fontFamily: 'var(--font-heading)',
              fontSize: 'var(--text-h3)',
              marginBottom: 'var(--space-4)',
            }}
          >
            Phase 01 Foundation Status
          </h2>

          <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {FOUNDATION_STATUS.map((entry) => (
              <div
                key={entry.label}
                className="min-w-0"
                style={{
                  backgroundColor: 'var(--color-bg)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-input)',
                  padding: 'var(--space-4)',
                }}
              >
                <dt
                  style={{
                    fontSize: 'var(--text-caption)',
                    color: 'var(--color-text-secondary)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.04em',
                    marginBottom: 'var(--space-1)',
                  }}
                >
                  {entry.label}
                </dt>
                <dd
                  style={{
                    margin: 0,
                    fontSize: 'var(--text-small)',
                    fontWeight: 600,
                    wordBreak: 'break-word',
                  }}
                >
                  {entry.value}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      </main>
    </div>
  );
}

export default LandingPage;
