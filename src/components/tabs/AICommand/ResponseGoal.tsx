import React from 'react';
import useAppStore from '../../../store/useAppStore';

const PRIORITY_COLORS = [
  { bg: 'bg-red-900 bg-opacity-50 border-red-700', badge: 'bg-red-600', text: 'text-red-300' },
  { bg: 'bg-orange-900 bg-opacity-50 border-orange-700', badge: 'bg-orange-600', text: 'text-orange-300' },
  { bg: 'bg-yellow-900 bg-opacity-50 border-yellow-700', badge: 'bg-yellow-600', text: 'text-yellow-300' },
  { bg: 'bg-blue-900 bg-opacity-50 border-blue-700', badge: 'bg-blue-600', text: 'text-blue-300' },
  { bg: 'bg-gray-800 border-gray-600', badge: 'bg-gray-600', text: 'text-gray-300' },
];

const ResponseGoal: React.FC = () => {
  const { analyzeResult } = useAppStore();

  const actions = analyzeResult?.can_card?.actions ?? [];
  const sopActions = analyzeResult?.sop?.required_actions ?? [];

  // CAN 액션 + SOP 필수 조치 합산 (중복 제거)
  const allActions = Array.from(new Set([...actions, ...sopActions]));

  return (
    <div className="text-white text-xs space-y-3 p-3">
      <p className="font-bold text-gray-300 mb-2">대응 우선 순위</p>

      {allActions.length > 0 ? (
        <div className="space-y-2">
          {allActions.slice(0, 5).map((action, i) => {
            const color = PRIORITY_COLORS[Math.min(i, PRIORITY_COLORS.length - 1)];
            return (
              <div
                key={i}
                className={`flex items-start gap-2 border rounded p-2 ${color.bg}`}
              >
                <span
                  className={`${color.badge} text-white text-xs font-bold px-1.5 py-0.5 rounded flex-shrink-0`}
                >
                  {['①', '②', '③', '④', '⑤'][i]}
                </span>
                <div>
                  <p className={`font-bold ${color.text}`}>{action}</p>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="text-gray-500">데이터 없음</p>
      )}

      {analyzeResult?.sop?.command_level && (
        <div className="border-t border-gray-600 pt-2">
          <p className="text-gray-400">
            지휘 수준:{' '}
            <span className="text-yellow-300">{analyzeResult.sop.command_level}</span>
          </p>
        </div>
      )}
    </div>
  );
};

export default ResponseGoal;
