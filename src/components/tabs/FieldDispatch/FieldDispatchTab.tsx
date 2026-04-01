import React, { useState } from 'react';
import useAppStore from '../../../store/useAppStore';
import type { FieldDispatchMenu } from '../../../types';
import { PROPERTY_LIST } from '../../../data/mockData';

const MENU_ITEMS: { key: FieldDispatchMenu; label: string; icon: React.ReactNode }[] = [
  {
    key: '새옴터',
    label: '새옴터',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" />
      </svg>
    ),
  },
  {
    key: '부동산포털',
    label: '부동산포털',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M12 3L2 12h3v8h6v-5h2v5h6v-8h3L12 3zm0 12.5c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5z" />
      </svg>
    ),
  },
  {
    key: '소방활동자료조사',
    label: '소방활동자료조사',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-5 14H7v-2h7v2zm3-4H7v-2h10v2zm0-4H7V7h10v2z" />
      </svg>
    ),
  },
  {
    key: '도로현황',
    label: '도로현황',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M1.5 0h3l1.5 9h13l1.5-9h3L21 12H3L1.5 0zM9 15h6v2H9v-2zm-1 3h8v2H8v-2zm.5 3h7l1 3H7.5l1-3z" />
      </svg>
    ),
  },
  {
    key: '국가물류',
    label: '국가물류',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M20 8h-3V4H3c-1.1 0-2 .9-2 2v11h2c0 1.66 1.34 3 3 3s3-1.34 3-3h6c0 1.66 1.34 3 3 3s3-1.34 3-3h2v-5l-3-4zm-.5 1.5l1.96 2.5H17V9.5h2.5zM6 18c-.55 0-1-.45-1-1s.45-1 1-1 1 .45 1 1-.45 1-1 1zm13 0c-.55 0-1-.45-1-1s.45-1 1-1 1 .45 1 1-.45 1-1 1z" />
      </svg>
    ),
  },
  {
    key: '날씨누리',
    label: '날씨누리',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M6.76 4.84l-1.8-1.79-1.41 1.41 1.79 1.79 1.42-1.41zM4 10.5H1v2h3v-2zm9-9.95h-2V3.5h2V.55zm7.45 3.91l-1.41-1.41-1.79 1.79 1.41 1.41 1.79-1.79zm-3.21 13.7l1.79 1.8 1.41-1.41-1.8-1.79-1.4 1.4zM20 10.5v2h3v-2h-3zm-8-5c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6-2.69-6-6-6zm-1 16.95h2V19.5h-2v2.95zm-7.45-3.91l1.41 1.41 1.79-1.8-1.41-1.41-1.79 1.8z" />
      </svg>
    ),
  },
];

const FieldDispatchTab: React.FC = () => {
  const { activeFieldDispatchMenu, setActiveFieldDispatchMenu } = useAppStore();

  return (
    <div className="flex w-full h-full">
      {/* Left sub-menu */}
      <div className="bg-sidebar flex-shrink-0 border-r border-gray-600" style={{ width: '120px' }}>
        <div className="px-2 py-2 border-b border-gray-600">
          <p className="text-gray-400 text-xs text-center">현장출동</p>
        </div>
        <div className="p-2 space-y-1">
          {MENU_ITEMS.map((item) => (
            <button
              key={item.key}
              onClick={() =>
                setActiveFieldDispatchMenu(
                  activeFieldDispatchMenu === item.key ? null : item.key
                )
              }
              className={`w-full flex flex-col items-center gap-1 px-2 py-2 rounded text-xs
                         transition-colors cursor-pointer ${
                           activeFieldDispatchMenu === item.key
                             ? 'bg-primary-blue text-white'
                             : 'bg-gray-700 text-gray-200 hover:bg-gray-600'
                         }`}
            >
              {item.icon}
              <span className="text-center leading-tight" style={{ fontSize: '10px' }}>
                {item.label}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Content area */}
      <div className="flex-1 overflow-hidden">
        {activeFieldDispatchMenu === null && (
          <div className="flex items-center justify-center h-full text-gray-500 text-sm">
            <div className="text-center">
              <p className="text-lg mb-2">현장출동</p>
              <p className="text-gray-600">항목은 예시입니다</p>
              <p className="text-gray-600 text-xs mt-2">좌측 메뉴에서 항목을 선택하세요</p>
            </div>
          </div>
        )}
        {activeFieldDispatchMenu === '새옴터' && <SaeomteoPanel />}
        {activeFieldDispatchMenu === '부동산포털' && <RealEstatePanel />}
        {activeFieldDispatchMenu === '소방활동자료조사' && <FireActivityPanel />}
        {activeFieldDispatchMenu === '도로현황' && <PlaceholderPanel title="도로현황" />}
        {activeFieldDispatchMenu === '국가물류' && <PlaceholderPanel title="국가물류" />}
        {activeFieldDispatchMenu === '날씨누리' && <WeatherPanel />}
      </div>
    </div>
  );
};

const SaeomteoPanel: React.FC = () => {
  const { analyzeResult } = useAppStore();
  const grnd = analyzeResult?.parsing?.incident_data?.GRND_NOFL;
  const floors = grnd ? Number(grnd) : 15;

  return (
    <div className="w-full h-full bg-gray-900 flex flex-col items-center justify-center p-4">
      <h3 className="text-white text-sm font-bold mb-4">새옴터 - 건물 도면</h3>
      <div className="w-full max-w-2xl bg-gray-800 border border-gray-600 rounded" style={{ height: '70%' }}>
        <div className="w-full h-full flex items-center justify-center">
          <div className="grid grid-cols-4 gap-2 p-4 w-full h-full">
            {Array.from({ length: floors }, (_, i) => (
              <div
                key={i}
                className={`rounded border text-white text-xs flex items-center justify-center
                           ${i === Math.floor(floors * 0.7) ? 'bg-red-700 border-red-500' : 'bg-gray-700 border-gray-500'}`}
              >
                {floors - i}층
              </div>
            ))}
          </div>
        </div>
      </div>
      <p className="text-gray-400 text-xs mt-2">
        빨간색: 화재 발생 추정 층 ({Math.floor(floors * 0.7) + 1 > floors ? floors : floors - Math.floor(floors * 0.7)}층)
      </p>
    </div>
  );
};

const RealEstatePanel: React.FC = () => {
  const [sigungu, setSigungu] = useState('부천시');
  const [eupmyeongdong, setEupmyeongdong] = useState('중동');
  const [addressType, setAddressType] = useState('일반');

  return (
    <div className="w-full h-full bg-gray-900 text-white text-xs overflow-y-auto p-4">
      <h3 className="text-sm font-bold mb-4 text-yellow-400">도유지조회</h3>
      <div className="space-y-3 max-w-lg">
        <div className="flex items-center gap-2">
          <label className="w-20 flex-shrink-0 text-gray-400">시군구</label>
          <select
            value={sigungu}
            onChange={(e) => setSigungu(e.target.value)}
            className="flex-1 bg-gray-700 border border-gray-500 rounded px-2 py-1 text-white"
          >
            <option>부천시</option>
            <option>수원시</option>
            <option>성남시</option>
          </select>
        </div>
        <div className="flex items-center gap-2">
          <label className="w-20 flex-shrink-0 text-gray-400">읍면동</label>
          <select
            value={eupmyeongdong}
            onChange={(e) => setEupmyeongdong(e.target.value)}
            className="flex-1 bg-gray-700 border border-gray-500 rounded px-2 py-1 text-white"
          >
            <option>중동</option>
            <option>상동</option>
            <option>원미동</option>
          </select>
        </div>
        <div className="flex items-center gap-2">
          <label className="w-20 flex-shrink-0 text-gray-400">주소유형</label>
          <div className="flex gap-2">
            {['일반', '지번'].map((t) => (
              <label key={t} className="flex items-center gap-1 cursor-pointer">
                <input
                  type="radio"
                  name="addressType"
                  value={t}
                  checked={addressType === t}
                  onChange={() => setAddressType(t)}
                  className="accent-yellow-400"
                />
                {t}
              </label>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <label className="w-20 flex-shrink-0 text-gray-400">재산종류</label>
          <select className="flex-1 bg-gray-700 border border-gray-500 rounded px-2 py-1 text-white">
            <option>전체</option>
            <option>토지</option>
            <option>건물</option>
          </select>
        </div>
        <button className="bg-primary-blue hover:bg-blue-700 text-white px-4 py-1.5 rounded transition-colors">
          조회
        </button>
      </div>

      <div className="mt-4">
        <h4 className="font-semibold mb-2 text-gray-300">조회 결과</h4>
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-gray-700">
              <th className="border border-gray-600 px-2 py-1">시군구</th>
              <th className="border border-gray-600 px-2 py-1">읍면동</th>
              <th className="border border-gray-600 px-2 py-1">유형</th>
              <th className="border border-gray-600 px-2 py-1">종류</th>
              <th className="border border-gray-600 px-2 py-1">면적</th>
            </tr>
          </thead>
          <tbody>
            {PROPERTY_LIST.map((p, i) => (
              <tr key={i} className={i % 2 === 0 ? 'bg-gray-800' : 'bg-gray-750'}>
                <td className="border border-gray-600 px-2 py-1">{p.sigungu}</td>
                <td className="border border-gray-600 px-2 py-1">{p.eupmyeongdong}</td>
                <td className="border border-gray-600 px-2 py-1">{p.type}</td>
                <td className="border border-gray-600 px-2 py-1">{p.category}</td>
                <td className="border border-gray-600 px-2 py-1">{p.size}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

const FireActivityPanel: React.FC = () => {
  const { analyzeResult, incidentList } = useAppStore();
  const data = analyzeResult?.parsing?.incident_data ?? null;
  const loc = analyzeResult?.location ?? null;
  const can = analyzeResult?.can_card ?? null;

  const str = (v: unknown): string => (v !== null && v !== undefined ? String(v) : '-');

  const incidentNo = incidentList[0]?.id
    ? `2026-${String(incidentList[0].id).padStart(8, '0')}`
    : '-';
  const created = str(incidentList[0]?.created_at);
  const address = str(loc?.full_address ?? loc?.extracted_address);
  const fireType = str(data?.FIRE_TYPE_NM);
  const usage = str(data?.FCLT_PLC_LCLSF_NM);
  const resources = can?.needs?.find((n) => n.label === '자원')?.value ?? '-';

  return (
    <div className="w-full h-full bg-gray-900 text-white text-xs overflow-y-auto p-4">
      <h3 className="text-sm font-bold mb-4 text-yellow-400">소방활동 자료조사서</h3>
      <div className="max-w-2xl space-y-3">
        <FormRow label="재난번호" value={incidentNo} />
        <FormRow label="재난유형" value={fireType !== '-' ? fireType : '화재'} />
        <FormRow label="발생일시" value={created} />
        <FormRow label="발생장소" value={address} />
        <FormRow label="건물명칭" value={str(loc?.full_address)} />
        <FormRow label="건물용도" value={usage !== '-' ? usage : '-'} />

        <div className="border-t border-gray-600 pt-3">
          <h4 className="text-yellow-300 font-semibold mb-2">피해현황</h4>
          <FormRow label="사망" value="-" />
          <FormRow label="부상" value="-" />
          <FormRow label="실종" value="-" />
          <FormRow label="재산피해" value="-" />
        </div>

        <div className="border-t border-gray-600 pt-3">
          <h4 className="text-yellow-300 font-semibold mb-2">출동현황</h4>
          <FormRow label="투입자원" value={resources} />
          <FormRow label="지휘수준" value={can?.needs?.find((n) => n.label === '지휘')?.value ?? '-'} />
        </div>

        <div className="border-t border-gray-600 pt-3">
          <h4 className="text-yellow-300 font-semibold mb-2">활동내용</h4>
          <textarea
            className="w-full bg-gray-700 border border-gray-500 rounded p-2 text-white resize-none"
            rows={4}
            defaultValue={
              analyzeResult?.sop?.reason ??
              incidentList[0]?.reporter_text ??
              '화재 발생으로 인해 출동. 인명구조 및 화재진압 활동 실시.'
            }
          />
        </div>

        <button className="bg-primary-blue hover:bg-blue-700 text-white px-4 py-1.5 rounded transition-colors">
          저장
        </button>
      </div>
    </div>
  );
};

const WeatherPanel: React.FC = () => {
  const { analyzeResult } = useAppStore();
  const w = analyzeResult?.weather ?? null;

  const skyLabel = (sky: number | null) => {
    if (sky === null) return '-';
    if (sky === 1) return '맑음';
    if (sky === 3) return '구름많음';
    if (sky === 4) return '흐림';
    return String(sky);
  };

  return (
    <div className="w-full h-full bg-gray-900 text-white text-xs overflow-y-auto p-4">
      <h3 className="text-sm font-bold mb-4 text-yellow-400">날씨누리 - 현장 기상</h3>
      {w ? (
        <div className="max-w-lg bg-gray-800 border border-gray-600 rounded p-4 space-y-2">
          <FormRow label="기온" value={w.temperature !== null ? `${w.temperature}°C` : '-'} />
          <FormRow label="습도" value={w.humidity !== null ? `${w.humidity}%` : '-'} />
          <FormRow label="풍속" value={w.wind_speed !== null ? `${w.wind_speed} m/s` : '-'} />
          <FormRow label="강수량" value={w.rainfall !== null ? `${w.rainfall} mm` : '-'} />
          <FormRow label="하늘상태" value={skyLabel(w.sky)} />
        </div>
      ) : (
        <div className="flex items-center justify-center h-32 text-gray-500">
          날씨 데이터 없음
        </div>
      )}
    </div>
  );
};

const FormRow: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="flex items-center gap-2">
    <span className="w-24 flex-shrink-0 text-gray-400">{label}</span>
    <span className="text-gray-100">{value}</span>
  </div>
);

const PlaceholderPanel: React.FC<{ title: string }> = ({ title }) => (
  <div className="flex items-center justify-center h-full text-gray-500">
    <div className="text-center">
      <p className="text-xl font-bold mb-2 text-gray-400">{title}</p>
      <p className="text-sm">외부 서비스 연동 예정</p>
    </div>
  </div>
);

export default FieldDispatchTab;
