interface TranslationIconProps {
  size?: number
  className?: string
}

/**
 * 「文 A」翻译图标：左侧中文「文」，右侧拉丁字母「A」，
 * 对应系统/浏览器里通用的“翻译 / 切换语言”图形，比地球仪更直观。
 * 用 SVG 绘制，随字号缩放，颜色继承 currentColor。
 */
export default function TranslationIcon({ size = 17, className }: TranslationIconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {/* 左：中文「文」的简化字形 */}
      <path d="M3.2 5.2h7.4" />
      <path d="M6.9 5.2v2.1" />
      <path d="M4.6 9.4c.9 1.9 2.5 3.3 4.6 4.1" />
      <path d="M9.6 9.4c-.9 1.9-2.5 3.3-4.6 4.1" />
      <path d="M4.4 15.2h5.2" />
      {/* 右：拉丁字母「A」 */}
      <path d="M13.4 20.4 17.9 8.6l4.5 11.8" />
      <path d="M14.9 16.6h6" />
    </svg>
  )
}
