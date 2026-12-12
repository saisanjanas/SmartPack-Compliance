import React from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const TOOLTIP_STYLE = {
  backgroundColor: '#FFF7EB',
  border: '1px solid #E8D3B5',
  borderRadius: '6px',
  fontSize: '12px',
  color: '#211F20',
};

export interface ComplianceSlice {
  name: string;
  value: number;
  color: string;
}

export const CompliancePieChart: React.FC<{ data: ComplianceSlice[] }> = ({
  data,
}) => (
  <div className="h-64 w-full">
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie
          data={data}
          dataKey="value"
          nameKey="name"
          cx="50%"
          cy="50%"
          innerRadius={52}
          outerRadius={82}
          paddingAngle={3}
        >
          {data.map((entry) => (
            <Cell key={entry.name} fill={entry.color} stroke="#FFF7EB" strokeWidth={2} />
          ))}
        </Pie>
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend
          verticalAlign="bottom"
          iconType="circle"
          wrapperStyle={{ fontSize: '12px', color: '#442222' }}
        />
      </PieChart>
    </ResponsiveContainer>
  </div>
);

export interface TrendPoint {
  period: string;
  compliant: number;
  nonCompliant: number;
  total?: number;
}

export const InspectionTrendsChart: React.FC<{ data: TrendPoint[] }> = ({ data }) => (
  <div className="h-64 w-full">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 10, right: 14, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id="compliantFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#2E6B47" stopOpacity={0.28} />
            <stop offset="95%" stopColor="#2E6B47" stopOpacity={0.02} />
          </linearGradient>
          <linearGradient id="violationFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#C65A27" stopOpacity={0.32} />
            <stop offset="95%" stopColor="#C65A27" stopOpacity={0.03} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#E8D3B5" strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#442222' }} stroke="#D5BFA0" />
        <YAxis tick={{ fontSize: 11, fill: '#442222' }} stroke="#D5BFA0" allowDecimals={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: '12px', color: '#442222' }} />
        <Area
          type="monotone"
          dataKey="compliant"
          name="Compliant"
          stroke="#2E6B47"
          strokeWidth={2}
          fill="url(#compliantFill)"
        />
        <Area
          type="monotone"
          dataKey="nonCompliant"
          name="Violations / Review"
          stroke="#C65A27"
          strokeWidth={2}
          fill="url(#violationFill)"
        />
      </AreaChart>
    </ResponsiveContainer>
  </div>
);

export interface BarDatum {
  label: string;
  count: number;
  fill?: string;
}

export const CategoryBarChart: React.FC<{
  data: BarDatum[];
  seriesLabel?: string;
}> = ({ data, seriesLabel = 'Count' }) => (
  <div className="h-64 w-full">
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} margin={{ top: 10, right: 12, left: -14, bottom: 8 }}>
        <CartesianGrid stroke="#E8D3B5" strokeDasharray="3 3" vertical={false} />
        <XAxis
          dataKey="label"
          tick={{ fontSize: 11, fill: '#442222' }}
          stroke="#D5BFA0"
          interval={0}
        />
        <YAxis tick={{ fontSize: 11, fill: '#442222' }} stroke="#D5BFA0" allowDecimals={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Bar dataKey="count" name={seriesLabel} radius={[4, 4, 0, 0]}>
          {data.map((item, idx) => (
            <Cell
              key={item.label}
              fill={item.fill || (idx % 2 === 0 ? '#8B3B20' : '#C65A27')}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  </div>
);
