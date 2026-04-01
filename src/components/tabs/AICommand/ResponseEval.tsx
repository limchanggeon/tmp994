import React from 'react';
import useAppStore from '../../../store/useAppStore';
import { analyzeIncident } from '../../../services/api';

const ResponseEval: React.FC = () => {
  const { setIsReassessing, analyzeResult, setAnalyzeResult, incidentList } = useAppStore();

  const sop = analyzeResult?.sop ?? null;
  const can = analyzeResult?.can_card ?? null;

  const handleReassess = async () => {
    setIsReassessing(true);
    const latest = incidentList[0];
    if (latest?.reporter_text) {
      const result = await analyzeIncident(
        latest.reporter_text,
        latest.address ?? null,
      );
      if (result) setAnalyzeResult(result);
    } else {
      // 백엔드 없을 때 3초 대기
      await new Promise((r) => setTimeout(r, 3000));
    }
    setIsReassessing(false);
  };

  // SOP 필수 조치를 체크리스트로 표시 (처음 5개)
  const sopChecklist = sop?.required_actions?.slice(0, 5) ?? [];

  return (
    <div className="text-white text-xs space-y-3 p-3">
      {/* Reassess button */}
      <div className="flex items-center justify-end">
        <button
          onClick={handleReassess}
          className="flex items-center gap-1.5 bg-yellow-500 hover:bg-yellow-400
                     text-black font-bold px-3 py-1.5 rounded text-xs transition-colors"
        >
          <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 fill-current">
            <path d="M17.65 6.35C16.2 4.9 14.21 4 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08c-.82 2.33-3.04 4-5.65 4-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z" />
          </svg>
          재평가
        </button>
      </div>

      <div>
        <p className="font-bold text-gray-300 mb-2">①평가요소</p>
        <ul className="space-y-1 pl-2 text-gray-300">
          {[
            '화재가 안정화 되는가',
            '규모와 복잡성이 확대 되는가',
            '안전 관련 이슈가 있는가',
            '대응 목표들이 효과적으로 달성되는지 변화가 필요한지 여부',
            '현재 자원 현황, 자원 상태는 충분한가',
          ].map((item, i) => (
            <li key={i} className="flex items-start gap-1">
              <span className="text-gray-500 flex-shrink-0">-</span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="border-t border-gray-600 pt-2">
        <p className="font-bold text-red-300 mb-2">②평가 결과</p>
        {can?.stage_label ? (
          <div
            className="bg-opacity-40 border rounded p-2"
            style={{
              backgroundColor: (can.stage_color ?? '#ef4444') + '33',
              borderColor: can.stage_color ?? '#ef4444',
            }}
          >
            <p className="font-bold mb-1" style={{ color: can.stage_color ?? '#ef4444' }}>
              {can.stage_label}
            </p>
            {can.conditions?.length > 0 && (
              <ul className="space-y-1 pl-2 text-gray-300">
                {can.conditions.slice(0, 3).map((c, i) => (
                  <li key={i} className="flex items-start gap-1">
                    <span className="text-red-400 flex-shrink-0">-</span>
                    <span>{c.text}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <p className="text-gray-500">데이터 없음</p>
        )}
      </div>

      <div className="border-t border-gray-600 pt-2">
        <p className="font-bold text-gray-300 mb-2">③SOP 준수 여부</p>
        {sopChecklist.length > 0 ? (
          <div className="space-y-1">
            {sopChecklist.map((item, i) => (
              <div key={i} className="flex items-center gap-2">
                <span className="w-4 h-4 flex items-center justify-center rounded text-xs flex-shrink-0 bg-gray-700 text-gray-400">
                  ○
                </span>
                <span className="text-gray-400">{item}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-gray-500">데이터 없음</p>
        )}
        {sop?.sop_references?.length ? (
          <p className="mt-2 text-gray-400">
            참조: <span className="text-blue-300">{sop.sop_references.join(', ')}</span>
          </p>
        ) : null}
      </div>
    </div>
  );
};

export default ResponseEval;
