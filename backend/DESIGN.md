# DESIGN TOKENS FOR GOOGLE STITCH (MCP)

This file exports UI design tokens aligned with the F1 prediction model outputs.

```json
{
  "meta": {
    "name": "F1 Predictor Tokens",
    "version": "1.0.0",
    "source": "fastf1+ergast+xgboost+monte_carlo"
  },
  "model": {
    "grid_position_weight": 0.375,
    "form_window_races": 5,
    "monte_carlo_iterations_default": 12000,
    "chaos": {
      "dnf_probability_per_car_lap": 0.006,
      "safety_car_probability_per_lap": 0.04
    }
  },
  "color": {
    "team": {
      "ferrari": "#ED1131",
      "mercedes": "#00D7B6",
      "redBull": "#3671C6",
      "mclaren": "#FF8000",
      "astonMartin": "#229971",
      "alpine": "#0090FF",
      "williams": "#005AFF",
      "haas": "#B6BABD",
      "rb": "#6692FF",
      "sauber": "#52E252"
    },
    "probability": {
      "high": "#22C55E",
      "medium": "#F59E0B",
      "low": "#EF4444"
    },
    "surface": {
      "primary": "#0B1220",
      "secondary": "#111827",
      "card": "#1F2937",
      "text": "#F9FAFB",
      "muted": "#9CA3AF"
    }
  },
  "typography": {
    "title": {
      "fontFamily": "Orbitron",
      "fontSize": 28,
      "fontWeight": 700,
      "lineHeight": 32
    },
    "subtitle": {
      "fontFamily": "Rajdhani",
      "fontSize": 18,
      "fontWeight": 600,
      "lineHeight": 24
    },
    "body": {
      "fontFamily": "Inter",
      "fontSize": 14,
      "fontWeight": 400,
      "lineHeight": 20
    },
    "mono": {
      "fontFamily": "JetBrains Mono",
      "fontSize": 12,
      "fontWeight": 500,
      "lineHeight": 16
    }
  },
  "spacing": {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 24,
    "xxl": 32
  },
  "radius": {
    "sm": 8,
    "md": 12,
    "lg": 18,
    "pill": 999
  },
  "component": {
    "predictionCard": {
      "background": "{color.surface.card}",
      "titleColor": "{color.surface.text}",
      "padding": "{spacing.lg}",
      "borderRadius": "{radius.lg}"
    },
    "probabilityBadge": {
      "paddingX": "{spacing.sm}",
      "paddingY": "{spacing.xs}",
      "radius": "{radius.pill}"
    }
  }
}
```
