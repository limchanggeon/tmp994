import type { IncidentInfo, Personnel, Vehicle } from '../types';

export const INCIDENT_INFO: IncidentInfo = {
  type: '숙박시설 화재',
  reportCount: 20,
  reportTime: '2024-08-22 19:39',
  buildingName: '코보스 호',
  address: '부천시 탈미구 중동 1159-',
  usage: '업무시설(오피스)',
  floors: '지상 15층/지하 3층',
  area: 12500,
  completionYear: 2018,
  structure: '철근콘크리트조',
  ownerName: '김철수',
  ownerPhone: '010-1234-5678',
  reporterName: '박영희',
  reporterPhone: '010-9876-5432',
  reportDetails: [
    '오피스텔 11층에서 화재 발생',
    '다수의 인명피해 우려',
    '엘리베이터 운행 중단',
    '비상계단으로 대피 중',
  ],
  warnings: [
    '11층 다수의 요구조자 발생',
    '석유류 물질 보관 가능성',
    '지하 주차장 연소확대 위험',
    '고압전선 접촉 위험',
  ],
  engineCount: 3,
  pumpCount: 2,
  tankCount: 1,
  personnelCount: 0,
  casualties: [
    { type: '사망', count: 0 },
    { type: '부상', count: 1 },
    { type: '실종', count: 1 },
  ],
  propertyDamage: {
    amount: 1000000,
    area: 1000,
  },
};

export const PERSONNEL_LIST: Personnel[] = [
  { name: '양창동', rank: '소방장', unit: '경기도소방재난본부' },
  { name: '이준호', rank: '소방교', unit: '경기도소방재난본부' },
  { name: '이진명', rank: '소방위', unit: '경기도소방재난본부' },
  { name: '허창욱', rank: '소방교', unit: '경기도소방재난본부' },
  { name: '이동호', rank: '소방사', unit: '경기도소방재난본부' },
];

export const VEHICLE_LIST: Vehicle[] = [
  { type: '펌프카', number: '경기 소방 1234', status: '출동중' },
  { type: '탱크차', number: '경기 소방 5678', status: '현장도착' },
  { type: '구조차', number: '경기 소방 9012', status: '출동중' },
];

export const COUNTERS = {
  광역: 0,
  화재: 26,
  구조: 33,
  구급: 141,
};

export const PROPERTY_LIST = [
  { sigungu: '부천시', eupmyeongdong: '중동', type: '일반', category: '토지', size: '150㎡' },
  { sigungu: '부천시', eupmyeongdong: '중동', type: '지번', category: '건물', size: '320㎡' },
  { sigungu: '부천시', eupmyeongdong: '상동', type: '일반', category: '토지', size: '200㎡' },
  { sigungu: '부천시', eupmyeongdong: '상동', type: '지번', category: '건물', size: '450㎡' },
];
