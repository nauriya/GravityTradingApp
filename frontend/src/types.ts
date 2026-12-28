export type NavPage =
  | 'dashboard'
  | 'market'
  | 'sectors'
  | 'sector-recs'
  | 'stock-recs'
  | 'my-stocks'
  | 'research'
  | 'chat'
  | 'analytics'
  | 'watchlist'
  | 'alerts'
  | 'settings';

export interface SectorItem {
  id: number;
  slug: string;
  name: string;
  parent_group: string;
  benchmark_index: string;
  is_emerging: boolean;
  is_cyclical: boolean;
  is_defensive: boolean;
  market_size_note: string;
  description: string;
  pillar_scores: Record<string, number>;
  perf_1w_pct: number;
  perf_1m_pct: number;
  perf_3m_pct: number;
  perf_1y_pct: number;
  relative_strength_vs_nifty: number;
  fii_flow_bias: string;
  dii_flow_bias: string;
  volume_ratio_20d: number;
  rotation_phase: string;
  valuation_pe: number;
  valuation_hist_avg_pe: number;
  valuation_assessment: string;
  esg_risk_level: string;
  recommended_horizon: string;
  short_term_outlook: string;
  medium_term_outlook: string;
  long_term_outlook: string;
  key_drivers: string[];
  major_risks: string[];
  geopolitical_impact: string;
  policy_impact: string;
  sustainability_outlook: string;
  upgrade_conditions: string[];
  invalidation_conditions: string[];
  composite_score: number;
  attractiveness_class: string;
  sector_rating: string;
  reasoning: string;
  top_companies: string[];
  source: string;
  data_status: string;
  updated_at: string;
}

export interface RecommendationItem {
  id: number;
  stock_id: number;
  symbol: string;
  company_name: string;
  sector_name: string;
  sub_sector: string;
  classification: string;
  horizon: string;
  is_paper: boolean;
  price_at_recommendation: number;
  current_price: number;
  entry_low: number;
  entry_high: number;
  target_1: number;
  target_2: number;
  stop_loss: number;
  trailing_stop_loss: number;
  expected_holding_duration: string;
  potential_upside_pct: number;
  potential_downside_pct: number;
  risk_reward_ratio: number;
  risk_classification: string;
  confidence_score: number;
  sector_score: number;
  fundamental_score: number;
  technical_score: number;
  sentiment_assessment: string;
  rationale: string;
  key_risks: string[];
  events_to_monitor: string[];
  invalidation_conditions: string[];
  evidence: string[];
  status: string;
  return_pct: number;
  peak_return_pct: number;
  trough_return_pct: number;
  next_review_date: string;
  concentration_overlay?: {
    level: string;
    current_sector_pct: number;
    message: string;
    suggested_priority: string;
  } | null;
  position_sizing?: {
    valid: boolean;
    recommended_qty: number;
    position_value_inr: number;
    risk_amount_inr: number;
    allocation_pct: number;
    binding_constraint?: string;
    note: string;
  } | null;
  source: string;
  data_status: string;
  created_at: string;
  updated_at: string;
}

export interface StockSummary {
  symbol: string;
  name: string;
  sector_name: string;
  sector_slug: string;
  sector_rating: string;
  sub_sector: string;
  market_cap_cr: number;
  market_cap_tier: string;
  sector_template: string;
  discovery_tags: string[];
  current_price: number;
  day_change_pct: number;
  fundamental_score: number;
  technical_score: number;
  sentiment_score: number;
  overall_quality_score: number;
  data_status: string;
}
