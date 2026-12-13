import { number, type Measure } from "./api";

/** Alarm sınırı koyulabilen ölçümler. */
export const MEASURES: Record<Measure, { name: string; unit: string; digits: number; example: [string, string] }> = {
  rms: { name: "Titreşim", unit: "", digits: 2, example: ["0,15", "0,25"] },
  temperature: { name: "Sıcaklık", unit: " °C", digits: 1, example: ["75", "90"] },
  motor_current: { name: "Motor akımı", unit: " A", digits: 1, example: ["8", "10"] },
};

export const limitText = (value: number, measure: Measure) =>
  value.toLocaleString("tr-TR", { maximumFractionDigits: 3 }) + MEASURES[measure].unit;

export const valueText = (value: number, measure: Measure) => number(value, MEASURES[measure].digits) + MEASURES[measure].unit;
