import React from 'react';
import useAppStore from '../../../store/useAppStore';
import type { FieldActivityMenu } from '../../../types';

const MENU_ITEMS: { key: FieldActivityMenu; label: string; icon: React.ReactNode }[] = [
  {
    key: 'SOP',
    label: 'SOP',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z" />
      </svg>
    ),
  },
  {
    key: '소화전지도',
    label: '소화전 지도',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-red-400">
        <path d="M19 3H5c-1.1 0-1.99.9-1.99 2L3 19c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-1 11h-4v4h-4v-4H6v-4h4V6h4v4h4v4z" />
      </svg>
    ),
  },
  {
    key: '위험물정보',
    label: '위험물정보',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-yellow-400">
        <path d="M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z" />
      </svg>
    ),
  },
  {
    key: '사고대응시스템',
    label: '사고대응시스템',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-red-500">
        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z" />
      </svg>
    ),
  },
  {
    key: 'CARIS',
    label: 'CARIS',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M21 6.5C21 4.57 18.99 3 16.5 3S12 4.57 12 6.5c0 1.54 1.23 2.84 2.97 3.29L13 14h-2c-.55 0-1 .45-1 1v4h-1c-.55 0-1 .45-1 1v1h8v-1c0-.55-.45-1-1-1h-1v-4c0-.55-.45-1-1-1h-2l-1.97-4.21C12.27 9.34 12 8.94 12 8.5 12 7.12 14.02 6 16.5 6S21 7.12 21 8.5v-2z" />
      </svg>
    ),
  },
  {
    key: 'ERGBOOK',
    label: 'ERG BOOK',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-orange-400">
        <path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4z" />
      </svg>
    ),
  },
];

const FieldActivityTab: React.FC = () => {
  const { activeFieldActivityMenu, setActiveFieldActivityMenu } = useAppStore();

  return (
    <div className="flex w-full h-full">
      {/* Left sub-menu */}
      <div className="bg-sidebar flex-shrink-0 border-r border-gray-600" style={{ width: '120px' }}>
        <div className="px-2 py-2 border-b border-gray-600">
          <p className="text-gray-400 text-xs text-center">현장활동</p>
        </div>
        <div className="p-2 space-y-1">
          {MENU_ITEMS.map((item) => (
            <button
              key={item.key}
              onClick={() =>
                setActiveFieldActivityMenu(
                  activeFieldActivityMenu === item.key ? null : item.key
                )
              }
              className={`w-full flex flex-col items-center gap-1 px-2 py-2 rounded text-xs
                         transition-colors cursor-pointer ${
                           activeFieldActivityMenu === item.key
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
      <div className="flex-1 overflow-hidden bg-gray-900">
        {activeFieldActivityMenu === null && (
          <div className="flex items-center justify-center h-full text-gray-500 text-sm">
            <div className="text-center">
              <p className="text-lg mb-2 text-gray-400">현장활동</p>
              <p className="text-gray-600">항목은 예시입니다</p>
              <p className="text-gray-600 text-xs mt-2">좌측 메뉴에서 항목을 선택하세요</p>
            </div>
          </div>
        )}
        {activeFieldActivityMenu === 'SOP' && <SOPPanel />}
        {activeFieldActivityMenu === '소화전지도' && <HydrantMapPanel />}
        {activeFieldActivityMenu === '위험물정보' && <HazmatPanel />}
        {activeFieldActivityMenu === '사고대응시스템' && <AccidentPanel />}
        {activeFieldActivityMenu === 'CARIS' && <CarisPanel />}
        {activeFieldActivityMenu === 'ERGBOOK' && <ErgBookPanel />}
      </div>
    </div>
  );
};

const SOPPanel: React.FC = () => {
  const { sopContext, analyzeResult } = useAppStore();
  const sop = analyzeResult?.sop ?? null;

  // SOP 컨텍스트에서 단계 정보 가져오기
  const stages = sopContext?.stages ?? null;

  return (
    <div className="h-full overflow-y-auto p-4 text-white text-xs">
      <h3 className="text-sm font-bold mb-4 text-yellow-400">SOP - 표준작전절차</h3>
      <div className="space-y-3 max-w-2xl">
        {/* 현재 사건 SOP */}
        {sop ? (
          <div className="bg-gray-800 border border-red-700 rounded p-3">
            <h4 className="text-red-400 font-bold mb-2">
              {sop.stage_kr ?? '현장'} 대응 SOP
              {sop.response_stage !== null && (
                <span className="ml-2 text-xs text-gray-400">({sop.response_stage}단계)</span>
              )}
            </h4>
            {sop.reason && (
              <p className="text-gray-300 mb-2 text-xs italic">{sop.reason}</p>
            )}
            {sop.required_actions?.length > 0 ? (
              <ol className="list-decimal list-inside space-y-1 text-gray-300">
                {sop.required_actions.map((action, i) => (
                  <li key={i}>{action}</li>
                ))}
              </ol>
            ) : (
              <p className="text-gray-500">필수 조치 없음</p>
            )}
            {sop.sop_references?.length > 0 && (
              <p className="mt-2 text-gray-400 text-xs">
                참조: {sop.sop_references.join(', ')}
              </p>
            )}
          </div>
        ) : (
          <div className="bg-gray-800 border border-red-700 rounded p-3">
            <h4 className="text-red-400 font-bold mb-2">고층 건물 화재 대응 SOP</h4>
            <ol className="list-decimal list-inside space-y-1 text-gray-300">
              <li>도착 즉시 현장 지휘관에게 상황 보고</li>
              <li>인명피해 현황 파악 및 구조 우선순위 결정</li>
              <li>화재 층수 및 확산 방향 파악</li>
              <li>비상계단 확보 및 피난 경로 안내</li>
              <li>급수 계획 수립 (소화전 위치 확인)</li>
              <li>고가사다리차 배치 위치 결정</li>
              <li>인접 건물 연소 방지 조치</li>
              <li>구조대원 진입 전 안전 확인</li>
            </ol>
          </div>
        )}

        {/* SOP 대응 단계 가이드 */}
        {stages && stages.length > 0 && (
          <div className="bg-gray-800 border border-yellow-700 rounded p-3">
            <h4 className="text-yellow-400 font-bold mb-2">대응 단계 가이드</h4>
            <div className="space-y-2">
              {stages.map((s) => (
                <div key={s.stage} className="pl-2 border-l-2 border-gray-600">
                  <p className="text-yellow-300 font-semibold">
                    {s.stage}단계 · {s.name}
                  </p>
                  <p className="text-gray-400">{s.criteria}</p>
                  <p className="text-gray-300">자원: {s.resources}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const HydrantMapPanel: React.FC = () => {
  const { buildingRisk } = useAppStore();
  const hydrant = buildingRisk?.nearest_hydrant ?? null;

  return (
    <div className="h-full p-4 text-white text-xs flex flex-col">
      <h3 className="text-sm font-bold mb-4 text-yellow-400">소화전 지도</h3>
      <div className="flex-1 bg-gray-700 rounded border border-gray-600 flex items-center justify-center">
        <div className="text-center text-gray-400">
          <div className="text-4xl mb-2">🗺️</div>
          <p>소화전 위치 지도</p>
          <p className="text-xs text-gray-500 mt-1">V-World 지도 API 연동 필요</p>
        </div>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-2">
        {hydrant ? (
          <div className="bg-red-900 border border-red-700 rounded p-2">
            <p className="text-red-300 text-xs font-bold">
              {hydrant.facility_type ?? '소화전'}{' '}
              {hydrant.distance_m !== null ? `(${hydrant.distance_m}m)` : ''}
            </p>
            {hydrant.water_pressure && (
              <p className="text-gray-300 text-xs">수압: {hydrant.water_pressure}</p>
            )}
            {hydrant.center_name && (
              <p className="text-gray-300 text-xs">관할: {hydrant.center_name}</p>
            )}
          </div>
        ) : (
          <div className="bg-gray-800 border border-gray-600 rounded p-2 text-center text-gray-500 text-xs">
            소화전 데이터 없음
          </div>
        )}
      </div>
    </div>
  );
};

const HazmatPanel: React.FC = () => (
  <div className="h-full overflow-y-auto p-4 text-white text-xs">
    <h3 className="text-sm font-bold mb-4 text-yellow-400">위험물 정보</h3>
    <div className="h-24 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
      위험물 데이터 없음
    </div>
  </div>
);

const AccidentPanel: React.FC = () => (
  <div className="h-full overflow-y-auto p-4 text-white text-xs">
    <h3 className="text-sm font-bold mb-4 text-yellow-400">사고대응시스템</h3>
    <div className="grid grid-cols-2 gap-3 max-w-2xl">
      {[
        { label: '화재', status: '진행중', color: 'bg-red-700' },
        { label: '인명구조', status: '진행중', color: 'bg-orange-700' },
        { label: '화재진압', status: '진행중', color: 'bg-yellow-700' },
        { label: '응급처치', status: '완료', color: 'bg-green-700' },
        { label: '현장통제', status: '진행중', color: 'bg-blue-700' },
        { label: '대기민원', status: '대기', color: 'bg-gray-700' },
      ].map((item) => (
        <div key={item.label} className={`${item.color} rounded p-3 border border-gray-600`}>
          <p className="font-bold">{item.label}</p>
          <p className="text-xs mt-1 opacity-80">{item.status}</p>
        </div>
      ))}
    </div>
  </div>
);

const CarisPanel: React.FC = () => (
  <div className="h-full overflow-y-auto p-4 text-white text-xs">
    <h3 className="text-sm font-bold mb-4 text-yellow-400">CARIS - 현장지원시스템</h3>
    <div className="bg-gray-800 border border-gray-600 rounded p-4 max-w-2xl">
      <p className="text-gray-300">CARIS 시스템 연동 대기 중...</p>
      <div className="mt-4 space-y-2">
        <div className="flex justify-between">
          <span className="text-gray-400">연결 상태</span>
          <span className="text-yellow-400">연결 중</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">서버 IP</span>
          <span>192.168.1.100</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">포트</span>
          <span>8080</span>
        </div>
      </div>
    </div>
  </div>
);

const ErgBookPanel: React.FC = () => (
  <div className="h-full overflow-y-auto p-4 text-white text-xs">
    <h3 className="text-sm font-bold mb-4 text-yellow-400">ERG BOOK - 비상대응지침</h3>
    <div className="space-y-3 max-w-2xl">
      <div className="bg-orange-900 border border-orange-600 rounded p-3">
        <h4 className="text-orange-300 font-bold mb-2">초기 격리 및 보호 조치</h4>
        <p className="text-gray-300">사고 발생 즉시 반경 100m 내 모든 인원 대피</p>
      </div>
      <div className="bg-gray-800 border border-gray-600 rounded p-3">
        <h4 className="text-gray-300 font-bold mb-2">소화 방법</h4>
        <ul className="space-y-1 text-gray-300">
          <li>• 소형화재: ABC 소화기 사용</li>
          <li>• 대형화재: 다량의 물로 냉각소화</li>
          <li>• 인화성 액체: 포소화약제 사용</li>
        </ul>
      </div>
    </div>
  </div>
);

export default FieldActivityTab;
