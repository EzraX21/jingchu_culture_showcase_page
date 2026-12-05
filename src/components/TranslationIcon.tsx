interface TranslationIconProps {
  size?: number
  className?: string
}

/**
 * Material Design 官方「translate」图标。
 *
 * 左侧是简体「文」，右侧是拉丁字母「A」，与 Google 翻译 / Chrome 语言设置
 * 使用同一套字形，用户一眼能认出这是“切换语言”。
 * 路径取自 Material Icons v12 (24px, translate)，实心绘制。
 */
export default function TranslationIcon({ size = 18, className }: TranslationIconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M12.87 15.07l-2.54-2.51.03-.03c1.74-1.94 2.98-4.17 3.71-6.53H17V4h-7V2H8v2H1v1.99h11.17C11.5 7.92 10.44 9.75 9 11.35 8.07 10.32 7.3 9.19 6.69 8h-2c.73 1.63 1.73 3.17 2.98 4.56l-5.09 5.02L4 19l5-5 3.11 3.11.76-2.04zM18.5 10h-2L12 22h2l1.12-3h4.75L21 22h2l-4.5-12zm-2.62 7l1.62-4.33L19.12 17h-3.24z" />
    </svg>
  )
}
