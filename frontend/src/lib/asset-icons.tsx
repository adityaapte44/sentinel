import {
  Landmark, Route, TrainFront, Home, Sun, Wind, Warehouse, Factory,
  GitBranch, Zap, RadioTower, Box,
} from "lucide-react";

import type { AssetType } from "@/lib/types";

export const ASSET_TYPE_ICONS: Record<AssetType, React.ComponentType<{ className?: string }>> = {
  bridge: Landmark,
  road: Route,
  rail: TrainFront,
  building_roof: Home,
  solar_farm: Sun,
  wind_turbine: Wind,
  warehouse: Warehouse,
  factory: Factory,
  pipeline: GitBranch,
  electrical_substation: Zap,
  tower: RadioTower,
  other: Box,
};
