// V-World API Configuration
// Replace VWORLD_API_KEY with your actual key
export const VWORLD_CONFIG = {
  API_KEY: 'YOUR_VWORLD_API_KEY_HERE',
  BASE_URL: 'https://api.vworld.kr/req/wmts/1.0.0',
  TILE_URL: (apiKey: string) =>
    `https://api.vworld.kr/req/wmts/1.0.0/${apiKey}/Base/{z}/{y}/{x}.png`,
  DEFAULT_CENTER: [126.9779, 37.5665] as [number, number], // Seoul
  DEFAULT_ZOOM: 15,
};
