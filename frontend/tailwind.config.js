/** Tailwind CSS 配置：自定义颜色、字体、阴影、圆角。 */
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#4F6EF7',  // 主色蓝
          light: '#EEF2FF',
          dark: '#3B5BDB',
        },
        secondary: {
          DEFAULT: '#10B981',  // 成功绿
          light: '#ECFDF5',
        },
        surface: '#FFFFFF',
        background: '#F5F7FB',
        border: '#E5E7EB',
        danger: {
          DEFAULT: '#EF4444',  // 危险红
          light: '#FEF2F2',
        },
        warning: {
          DEFAULT: '#F59E0B',  // 警告黄
          light: '#FFFBEB',
        },
        'text-primary': '#1E293B',
        'text-secondary': '#64748B',
      },
      fontFamily: {
        sans: ['Inter', 'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px 0 rgba(0,0,0,0.04), 0 1px 2px -1px rgba(0,0,0,0.03)',
        'card-hover': '0 4px 12px 0 rgba(0,0,0,0.06)',
        modal: '0 20px 60px -12px rgba(0,0,0,0.15)',
      },
      borderRadius: {
        DEFAULT: '8px',
        lg: '12px',
        xl: '16px',
      },
    },
  },
  plugins: [],
}
