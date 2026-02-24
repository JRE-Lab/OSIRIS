"use client";

export default function OrbatPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Order of Battle</h1>
        <p className="text-sm text-gray-400 mt-1">Capability matrix, collection planning, assessment management</p>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Capability Matrix</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 text-xs uppercase">
                <th className="text-left pb-2">Dimension</th>
                <th className="text-center pb-2">Assessment</th>
                <th className="text-center pb-2">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {["Personnel & Training", "C2 Structure", "Platforms & Weapons", "Logistics & Sustainment", "Cyber & ISR", "Operational History"].map((dim) => (
                <tr key={dim}>
                  <td className="py-2 text-gray-300">{dim}</td>
                  <td className="py-2 text-center text-gray-500">—</td>
                  <td className="py-2 text-center text-gray-500">—</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-xs text-gray-600 mt-3">Create an assessment to populate the capability matrix</p>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Collection Plan</h2>
          <div className="space-y-3">
            <div className="bg-gray-800/50 rounded-lg p-3">
              <p className="text-sm text-gray-300">Intelligence Question</p>
              <p className="text-xs text-gray-500 mt-1">Define your primary intelligence question to guide collection</p>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-3">
              <p className="text-sm text-gray-300">Assumptions & Constraints</p>
              <p className="text-xs text-gray-500 mt-1">Document known assumptions and collection constraints</p>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-3">
              <p className="text-sm text-gray-300">Source Map</p>
              <p className="text-xs text-gray-500 mt-1">Map sources to collection tasks with priority and status</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
