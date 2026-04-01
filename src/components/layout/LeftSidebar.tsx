import React from 'react';
import useAppStore from '../../store/useAppStore';

const LeftSidebar: React.FC = () => {
  const { analyzeResult, incidentList, buildingLedger } = useAppStore();

  const data = analyzeResult?.parsing?.incident_data ?? null;
  const loc = analyzeResult?.location ?? null;
  const can = analyzeResult?.can_card ?? null;
  const parsing = analyzeResult?.parsing ?? null;

  const str = (v: unknown): string | null =>
    v !== undefined && v !== null && v !== '' ? String(v) : null;

  const incidentType = str(data?.FIRE_TYPE_NM) ?? str(can?.stage_kr) ?? null;
  const reportCount = incidentList.length > 0 ? incidentList.length : null;
  const reportTime = str(incidentList[0]?.created_at) ?? null;
  const buildingName = str(loc?.full_address) ?? str(loc?.extracted_address) ?? null;
  const address = str(loc?.extracted_address) ?? null;

  // 건축물대장 우선, 없으면 null (ML 추론값 사용 안 함)
  const usage = buildingLedger?.mainPurpsCdNm ?? null;
  const floors = buildingLedger
    ? `지상 ${buildingLedger.grndFlrCnt ?? '-'}층/지하 ${buildingLedger.ugrndFlrCnt ?? '-'}층`
    : null;
  const area = buildingLedger?.totArea ?? null;
  const structure = buildingLedger?.strctCdNm ?? null;
  const useAprDay = buildingLedger?.useAprDay ?? null;

  const reportDetails: string[] = parsing?.notes?.length ? parsing.notes : [];
  const warnings: string[] = parsing?.warnings?.length ? parsing.warnings : [];

  const canResources = can?.needs?.find((n) => n.label === '자원')?.value ?? null;

  return (
    <aside
      className="bg-sidebar flex-shrink-0 overflow-y-auto text-white text-xs"
      style={{ width: '210px', minWidth: '210px' }}
    >
      {/* Incident type header */}
      <div className="bg-red-800 px-3 py-2 flex items-center gap-2">
        <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-orange-300 flex-shrink-0">
          <path d="M17.66 11.2C17.43 10.9 17.15 10.64 16.89 10.38C16.22 9.78 15.46 9.35 14.82 8.72C13.33 7.26 13 4.85 13.95 3C13 3.23 12.17 3.75 11.46 4.32C8.87 6.4 7.85 10.07 9.07 13.22C9.11 13.32 9.15 13.42 9.15 13.55C9.15 13.77 9 13.97 8.8 14.05C8.57 14.15 8.33 14.09 8.14 13.93C8.08 13.88 8.04 13.83 8 13.76C6.87 12.33 6.69 10.28 7.45 8.64C5.78 10 4.87 12.3 5 14.47C5.06 14.97 5.12 15.47 5.29 15.97C5.43 16.57 5.7 17.17 6 17.7C7.08 19.43 8.95 20.67 10.96 20.92C13.1 21.19 15.39 20.8 17.03 19.32C18.86 17.66 19.5 15 18.56 12.72L18.43 12.46C18.22 12 17.66 11.2 17.66 11.2Z" />
        </svg>
        <div className="flex flex-col flex-1 min-w-0">
          <span className="font-bold text-sm leading-tight">{incidentType ?? '화재'}</span>
        </div>
        <span className="bg-red-500 text-white text-xs px-1.5 py-0.5 rounded font-bold flex-shrink-0">
          신고 {reportCount !== null ? `${reportCount}건` : '-'}
        </span>
      </div>

      <div className="px-3 py-2 space-y-2">
        {/* Report time */}
        <InfoRow label="신고시각" value={reportTime} />

        {/* Building info */}
        <div className="border-t border-gray-600 pt-2">
          <p className="font-bold text-yellow-300 mb-1">{buildingName ?? '-'}</p>
          <p className="text-gray-300 leading-relaxed">{address ?? '-'}</p>
        </div>

        <div className="border-t border-gray-600 pt-2 space-y-1">
          <InfoRow label="용도" value={usage || null} />
          <InfoRow label="층수" value={floors} />
          <InfoRow label="연면적" value={area !== null ? `${area.toLocaleString()}㎡` : null} />
          <InfoRow label="준공" value={useAprDay} />
          <InfoRow label="구조" value={structure} />
        </div>

        {/* Contact info */}
        <div className="border-t border-gray-600 pt-2 space-y-1">
          <p className="text-gray-400 font-semibold mb-0.5">건물주/신고자</p>
          <InfoRow label="건물주" value={null} />
          <InfoRow label="신고자" value={null} />
        </div>

        {/* Report details */}
        <div className="border-t border-gray-600 pt-2">
          <p className="text-gray-400 font-semibold mb-1">신고정보</p>
          {reportDetails.length > 0 ? (
            <ul className="space-y-0.5">
              {reportDetails.map((d, i) => (
                <li key={i} className="flex items-start gap-1 text-gray-200">
                  <span className="text-gray-500 flex-shrink-0">•</span>
                  <span className="leading-relaxed">{d}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500">-</p>
          )}
        </div>

        {/* Warnings */}
        <div className="border-t border-gray-600 pt-2">
          <p className="text-red-400 font-semibold mb-1">⚠ 주의사항</p>
          {warnings.length > 0 ? (
            <ul className="space-y-0.5">
              {warnings.map((w, i) => (
                <li key={i} className="flex items-start gap-1 text-red-300">
                  <span className="flex-shrink-0">•</span>
                  <span className="leading-relaxed">{w}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500">-</p>
          )}
        </div>

        {/* Dispatch force */}
        <div className="border-t border-gray-600 pt-2">
          <p className="text-gray-400 font-semibold mb-1">출동소방력</p>
          <div className="flex items-center gap-1 flex-wrap">
            {canResources ? (
              <span className="bg-gray-700 px-1.5 py-0.5 rounded text-xs">{canResources}</span>
            ) : (
              <span className="text-gray-500">-</span>
            )}
          </div>
        </div>

        {/* Casualties */}
        <div className="border-t border-gray-600 pt-2">
          <p className="text-gray-400 font-semibold mb-1">사상자/실종자</p>
          <p className="text-gray-500">-</p>
        </div>

        {/* Property damage */}
        <div className="border-t border-gray-600 pt-2">
          <p className="text-gray-400 font-semibold mb-1">재산피해</p>
          <p className="text-gray-500">-</p>
        </div>
      </div>
    </aside>
  );
};

interface InfoRowProps {
  label: string;
  value: string | null;
}

const InfoRow: React.FC<InfoRowProps> = ({ label, value }) => (
  <div className="flex gap-1">
    <span className="text-gray-400 flex-shrink-0 w-12">{label}</span>
    <span className="text-gray-100 flex-1 leading-relaxed">{value ?? '-'}</span>
  </div>
);

export default LeftSidebar;
