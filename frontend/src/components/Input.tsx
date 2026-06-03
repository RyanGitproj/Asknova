import React from 'react';

interface InputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'onChange'> {
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onKeyDown?: (e: React.KeyboardEvent<HTMLInputElement>) => void;
}

const Input: React.FC<InputProps> = ({
  value,
  onChange,
  onKeyDown,
  placeholder,
  type = 'text',
  disabled = false,
  className = '',
  ...rest
}) => {
  return (
    <input
      type={type}
      value={value}
      onChange={onChange}
      onKeyDown={onKeyDown}
      placeholder={placeholder}
      disabled={disabled}
      className={`
        w-full rounded-lg border border-nova-dark-border bg-nova-dark-card
        px-4 py-2.5 text-sm text-white placeholder-gray-500
        transition-all duration-200 ease-in-out
        focus:outline-none focus:border-nova-green focus:ring-1 focus:ring-nova-green/50
        disabled:opacity-50 disabled:cursor-not-allowed
        ${className}
      `}
      {...rest}
    />
  );
};

export default Input;
