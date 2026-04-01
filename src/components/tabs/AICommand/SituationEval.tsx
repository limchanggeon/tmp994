import React from 'react';
import useAppStore from '../../../store/useAppStore';

const SituationEval: React.FC = () => {
  const { analyzeResult } = useAppStore();

  const parsing = analyzeResult?.parsing ?? null;
  const can = analyzeResult?.can_card ?? null;
  const sop = analyzeResult?.sop ?? null;
  const ml = analyzeResult?.ml ?? null;

  // ①수집된 정보: incident_labels에서 추출
  const collectedInfo: string[] = (() => {
    if (!parsing?.incident_labels) return [];
    return Object.values(parsing.incident_labels)
      .filter((l) => l.value !== null && l.value !== undefined && l.value !== '')
      .map((l) => `${l.label}: ${l.value}${l.unit ? ' ' + l.unit : ''}`);
  })();

  // ②상황평가: CAN 조건 + 경고 + ML 리스크
  const situationItems: { text: string; isRisk: boolean }[] = (() => {
    const items: { text: string; isRisk: boolean }[] = [];
    if (can?.conditions?.length) {
      can.conditions.forEach((c) => items.push({ text: c.text, isRisk: true }));
    }
    if (parsing?.warnings?.length) {
      parsing.warnings.forEach((w) => items.push({ text: w, isRisk: true }));
    }
    if (ml?.risk_probability !== null && ml?.risk_probability !== undefined) {
      const pct = Math.round(ml.risk_probability * 100);
      items.push({ text: `ML 화재 위험도: ${pct}%`, isRisk: pct >= 50 });
    }
    if (sop?.reason) {
      items.push({ text: sop.reason, isRisk: false });
    }
    return items;
  })();

  return (
    <div className="text-white text-xs space-y-3 p-3">
      <div>
        <p className="font-bold text-blue-300 mb-2">①수집된 정보</p>
        {collectedInfo.length > 0 ? (
          <ul className="space-y-1 text-gray-300">
            {collectedInfo.map((info, i) => (
              <li key={i} className="flex items-start gap-1">
                <span className="text-gray-500 flex-shrink-0">-</span>
                <span>{info}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-gray-500">데이터 없음</p>
        )}
      </div>

      <div className="border-t border-gray-600 pt-2">
        <p className="font-bold text-blue-300 mb-2">②상황평가</p>
        {situationItems.length > 0 ? (
          <ul className="space-y-1 text-gray-300">
            {situationItems.map((item, i) => (
              <li key={i} className="flex items-start gap-1">
                <span className={`flex-shrink-0 ${item.isRisk ? 'text-red-400' : 'text-gray-500'}`}>-</span>
                <span>{item.text}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-gray-500">데이터 없음</p>
        )}
      </div>
    </div>
  );
};

export default SituationEval;
