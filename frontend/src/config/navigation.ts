import type { LucideIcon } from "lucide-react";

import {

  Activity,

  BarChart3,

  Clock,

  Gauge,

  HeartPulse,

  Layers,

  ScanLine,

  SlidersHorizontal,

} from "lucide-react";



export const APP_BRAND = {

  title: "Informe integral de Imagenología",

  subtitle: "Caja del Seguro Social · Panamá",

  shortTitle: "Imagenología CSS",

} as const;



export type InformeSection = {

  id: string;

  path: string;

  label: string;

  description: string;

  icon: LucideIcon;

  implemented: boolean;

};



export const INFORME_SECTIONS: InformeSection[] = [

  {

    id: "capacidad",

    path: "/app/informe/capacidad",

    label: "Análisis de capacidad",

    description: "Capacidad instalada vs. producción real por modalidad y recurso.",

    icon: Gauge,

    implemented: true,

  },

  {

    id: "escenarios",

    path: "/app/informe/escenarios",

    label: "Escenarios",

    description: "Simulador what-if de equipos, técnicos y radiólogos.",

    icon: SlidersHorizontal,

    implemented: true,

  },

  {

    id: "rfm",

    path: "/app/informe/rfm",

    label: "RFM por UE",

    description: "Recencia, frecuencia y valor de tipos de estudio por unidad ejecutora.",

    icon: Layers,

    implemented: true,

  },

  {

    id: "turnos",

    path: "/app/informe/turnos",

    label: "Rol de turnos",

    description: "Modelo nacional de turnos según lineamientos CSS.",

    icon: Activity,

    implemented: true,

  },

  {

    id: "mamas",

    path: "/app/informe/mamas",

    label: "Clínicas de mamas",

    description: "Detección temprana e inteligencia artificial Lunit.",

    icon: HeartPulse,

    implemented: true,

  },

  {

    id: "tuberculosis",

    path: "/app/informe/tuberculosis",

    label: "TB / nódulos pulmonares",

    description: "Seguimiento con IA Lunit en radiología torácica.",

    icon: ScanLine,

    implemented: true,

  },

  {

    id: "productividad-puntos",

    path: "/app/informe/productividad-puntos",

    label: "Productividad (puntos)",

    description: "Productividad en puntos — últimos 12 meses.",

    icon: BarChart3,

    implemented: true,

  },

  {

    id: "tiempos-mamas",

    path: "/app/informe/tiempos-mamas",

    label: "Tiempos mamografías",

    description: "Análisis de tiempos de informe — últimos 12 meses.",

    icon: Clock,

    implemented: true,

  },

];



export const DEFAULT_INFORME_PATH = INFORME_SECTIONS[0].path;



export function findSectionByPath(pathname: string): InformeSection | undefined {

  return INFORME_SECTIONS.find((s) => pathname === s.path || pathname.startsWith(`${s.path}/`));

}


