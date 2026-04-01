import React from 'react';
import useAppStore from '../../../store/useAppStore';

const DisasterDetailPanel: React.FC = () => {
  const { analyzeResult, incidentList, buildingLedger } = useAppStore();

  const data = analyzeResult?.parsing?.incident_data ?? null;
  const can = analyzeResult?.can_card ?? null;
  const ml = analyzeResult?.ml ?? null;

  const str = (v: unknown): string | null =>
    v !== undefined && v !== null && v !== '' ? String(v) : null;

  const reportCount = incidentList.length > 0 ? incidentList.length : null;
  const incidentType = str(data?.FIRE_TYPE_NM) ?? null;
  const created = str(incidentList[0]?.created_at);

  const riskPct =
    ml?.risk_probability !== null && ml?.risk_probability !== undefined
      ? `${Math.round(ml.risk_probability * 100)}%`
      : null;

  return (
    <div className="absolute inset-0 bg-navy bg-opacity-95 overflow-y-auto z-20 text-white text-xs">
      <div className="p-4 space-y-4">
        <h2 className="text-base font-bold text-yellow-400 border-b border-gray-600 pb-2">
          상세 재난정보 내역
        </h2>

        {/* 상세신고건수 */}
        <Section title="상세신고건수">
          {reportCount !== null ? (
            <div className="bg-gray-800 border border-gray-600 rounded p-3">
              <p className="text-white font-bold text-sm">{reportCount}건</p>
              {incidentType && <p className="text-gray-400 mt-1">{incidentType}</p>}
              {created && <p className="text-gray-400 mt-1">최초 접수: {created}</p>}
            </div>
          ) : (
            <div className="h-16 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
              신고 건수 데이터 없음
            </div>
          )}
        </Section>

        {/* 상세건축물정보 — 건축물대장 우선, fallback VWorld */}
        <Section title="상세건축물정보">
          {buildingLedger ? (
            <div className="bg-gray-800 border border-gray-600 rounded p-3 space-y-1">
              {(buildingLedger.newPlatPlc || buildingLedger.platPlc) && (
                <InfoRow label="주소" value={(buildingLedger.newPlatPlc ?? buildingLedger.platPlc)!} />
              )}
              {buildingLedger.bldNm && <InfoRow label="건물명" value={buildingLedger.bldNm} />}
              {(buildingLedger.grndFlrCnt !== null || buildingLedger.ugrndFlrCnt !== null) && (
                <InfoRow label="층수" value={`지상 ${buildingLedger.grndFlrCnt ?? '-'}층 / 지하 ${buildingLedger.ugrndFlrCnt ?? '-'}층`} />
              )}
              {buildingLedger.totArea !== null && (
                <InfoRow label="연면적" value={`${buildingLedger.totArea.toLocaleString()}㎡`} />
              )}
              {buildingLedger.platArea !== null && (
                <InfoRow label="대지면적" value={`${buildingLedger.platArea.toLocaleString()}㎡`} />
              )}
              {buildingLedger.strctCdNm && <InfoRow label="구조" value={buildingLedger.strctCdNm} />}
              {buildingLedger.mainPurpsCdNm && <InfoRow label="용도" value={buildingLedger.mainPurpsCdNm} />}
              {buildingLedger.bcRat !== null && <InfoRow label="건폐율" value={`${buildingLedger.bcRat}%`} />}
              {buildingLedger.vlRat !== null && <InfoRow label="용적율" value={`${buildingLedger.vlRat}%`} />}
              {buildingLedger.useAprDay && <InfoRow label="사용승인" value={buildingLedger.useAprDay} />}
              {riskPct && <InfoRow label="ML 위험도" value={riskPct} />}
            </div>
          ) : (
            <div className="h-16 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
              건축물 정보 없음
            </div>
          )}
        </Section>

        {/* 상세신고정보 */}
        <Section title="상세신고정보">
          {analyzeResult?.parsing?.notes?.length ? (
            <div className="bg-gray-800 border border-gray-600 rounded p-3">
              <ul className="space-y-1">
                {analyzeResult.parsing.notes.map((note, i) => (
                  <li key={i} className="flex gap-1 text-gray-200">
                    <span className="text-gray-500">•</span>
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <div className="h-16 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
              신고 정보 데이터 없음
            </div>
          )}
        </Section>

        {/* 출동인원 */}
        <Section title="출동인원">
          <div className="h-16 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
            출동인원 데이터 없음 (API 미연동)
          </div>
        </Section>

        {/* 차량동원목록 */}
        <Section title="차량동원목록">
          <div className="h-16 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
            차량동원 데이터 없음 (API 미연동)
          </div>
        </Section>

        {/* 사상자 내역 */}
        <Section title="사상자 내역">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-gray-700">
                <th className="border border-gray-600 px-2 py-1">구분</th>
                <th className="border border-gray-600 px-2 py-1">인원</th>
              </tr>
            </thead>
            <tbody>
              {[
                { type: '사망', count: null },
                { type: '부상', count: null },
              ].map((c, i) => (
                <tr key={i} className="bg-gray-800">
                  <td className="border border-gray-600 px-2 py-1 text-center">{c.type}</td>
                  <td className="border border-gray-600 px-2 py-1 text-center">
                    {c.count !== null ? `${c.count}명` : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>

        {/* 투입 유관기관내역 */}
        <Section title="투입 유관기관내역">
          {can?.needs?.find((n) => n.label === '자원') ? (
            <div className="bg-gray-800 border border-gray-600 rounded p-2">
              <p className="text-white">{can.needs.find((n) => n.label === '자원')?.value}</p>
            </div>
          ) : (
            <div className="h-12 bg-gray-800 border border-gray-600 rounded flex items-center justify-center text-gray-500">
              투입된 유관기관 없음
            </div>
          )}
        </Section>

        {/* 재산피해 내역 */}
        <Section title="재산피해 내역">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-gray-700">
                <th className="border border-gray-600 px-2 py-1">항목</th>
                <th className="border border-gray-600 px-2 py-1">내용</th>
              </tr>
            </thead>
            <tbody>
              <tr className="bg-gray-800">
                <td className="border border-gray-600 px-2 py-1">피해금액</td>
                <td className="border border-gray-600 px-2 py-1">-</td>
              </tr>
              <tr className="bg-gray-750">
                <td className="border border-gray-600 px-2 py-1">피해면적</td>
                <td className="border border-gray-600 px-2 py-1">-</td>
              </tr>
            </tbody>
          </table>
        </Section>

        {/* 실종자 내역 */}
        <Section title="실종자 내역">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-gray-700">
                <th className="border border-gray-600 px-2 py-1">실종자 수</th>
              </tr>
            </thead>
            <tbody>
              <tr className="bg-gray-800">
                <td className="border border-gray-600 px-2 py-1 text-center">-</td>
              </tr>
            </tbody>
          </table>
        </Section>
      </div>
    </div>
  );
};

const Section: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div>
    <h3 className="text-yellow-300 font-semibold mb-2 text-xs">{title}</h3>
    {children}
  </div>
);

const InfoRow: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="flex gap-2">
    <span className="text-gray-400 flex-shrink-0 w-16">{label}</span>
    <span className="text-gray-100">{value}</span>
  </div>
);

export default DisasterDetailPanel;
