import type { ComponentType } from "react";
import type { Finding } from "../../types/findings";
import ContagionPanel from "./ContagionPanel";
import CorrelationPanel from "./CorrelationPanel";
import GenericPanel from "./GenericPanel";
import MicrostructurePanel from "./MicrostructurePanel";
import MomentumPanel from "./MomentumPanel";
import PriceJumpPanel from "./PriceJumpPanel";
import SectorRotationPanel from "./SectorRotationPanel";
import VolRegimePanel from "./VolRegimePanel";
import VolumeSpikePanel from "./VolumeSpikePanel";

export const PANEL_REGISTRY: Record<string, ComponentType<{ finding: Finding }>> = {
  volume_spike: VolumeSpikePanel,
  price_jump: PriceJumpPanel,
  vol_regime_change: VolRegimePanel,
  momentum_injection: MomentumPanel,
  sudden_correlation: CorrelationPanel,
  contagion: ContagionPanel,
  sector_rotation: SectorRotationPanel,
  microstructure_noise: MicrostructurePanel,
};

export function resolvePanel(type: string): ComponentType<{ finding: Finding }> {
  return PANEL_REGISTRY[type] ?? GenericPanel;
}
