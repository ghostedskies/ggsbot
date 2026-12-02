import { useCallback, useEffect, useState } from 'react';

const MAX_DIGITS = 12;
const KEYS = [
  { label: 'AC', action: 'clear', kind: 'utility', aria: 'Clear all' },
  { label: '±', action: 'sign', kind: 'utility', aria: 'Toggle sign' },
  { label: '%', action: 'percent', kind: 'utility', aria: 'Percent' },
  { label: '÷', action: 'operator', value: '/', kind: 'operator', aria: 'Divide' },
  { label: '7', action: 'digit', kind: 'number' },
  { label: '8', action: 'digit', kind: 'number' },
  { label: '9', action: 'digit', kind: 'number' },
  { label: '×', action: 'operator', value: '*', kind: 'operator', aria: 'Multiply' },
  { label: '4', action: 'digit', kind: 'number' },
  { label: '5', action: 'digit', kind: 'number' },
  { label: '6', action: 'digit', kind: 'number' },
  { label: '−', action: 'operator', value: '-', kind: 'operator', aria: 'Subtract' },
  { label: '1', action: 'digit', kind: 'number' },
  { label: '2', action: 'digit', kind: 'number' },
  { label: '3', action: 'digit', kind: 'number' },
  { label: '+', action: 'operator', value: '+', kind: 'operator', aria: 'Add' },
  { label: '0', action: 'digit', kind: 'number', wide: true },
  { label: '.', action: 'decimal', kind: 'number', aria: 'Decimal point' },
  { label: '⌫', action: 'backspace', kind: 'utility', aria: 'Backspace' },
  { label: '=', action: 'equals', kind: 'equals', aria: 'Equals' },
];

const pretty = (value) => value.replace(/\*/g, '×').replace(/\//g, '÷').replace(/-/g, '−');

function formatResult(value) {
  if (!Number.isFinite(value)) return 'Error';
  if (Object.is(value, -0)) return '0';
  const rounded = Number.parseFloat(value.toPrecision(10));
  return String(rounded).slice(0, MAX_DIGITS + 3);
}

function SegmentDisplay({ value }) {
  const segmentMap = {
    '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc',
    '5': 'afgcd', '6': 'afgecd', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd',
    '-': 'g',
  };
  const chars = value.length > MAX_DIGITS ? value.slice(0, MAX_DIGITS) : value;

  return (
    <div className="lcd" aria-label={`Display: ${value}`} role="status" aria-live="polite">
      <span className="lcd-ghost" aria-hidden="true">888888888888</span>
      <span className="lcd-value" aria-hidden="true">
        {chars.split('').map((char, index) => {
          if (char === '.') return <span className="decimal" key={`dot-${index}`} />;
          if (char === 'E') return <span className="error-letter" key={`err-${index}`}>E</span>;
          if (char.toLowerCase() === 'r') return <span className="error-letter" key={`err-${index}`}>r</span>;
          const lit = segmentMap[char] ?? '';
          return (
            <span className={`digit ${char === '-' ? 'minus-digit' : ''}`} key={`${char}-${index}`}>
              {'abcdefg'.split('').map((segment) => (
                <i className={`segment segment-${segment} ${lit.includes(segment) ? 'lit' : ''}`} key={segment} />
              ))}
            </span>
          );
        })}
      </span>
    </div>
  );
}

export default function Calculator() {
  const [display, setDisplay] = useState('0');
  const [storedValue, setStoredValue] = useState(null);
  const [operator, setOperator] = useState(null);
  const [waitingForOperand, setWaitingForOperand] = useState(false);
  const [justEvaluated, setJustEvaluated] = useState(false);
  const [lastOperation, setLastOperation] = useState(null);

  const clear = useCallback(() => {
    setDisplay('0');
    setStoredValue(null);
    setOperator(null);
    setWaitingForOperand(false);
    setJustEvaluated(false);
    setLastOperation(null);
  }, []);

  const inputDigit = useCallback((digit) => {
    setDisplay((current) => {
      if (current === 'Error' || waitingForOperand || justEvaluated) return digit;
      if (current.replace('-', '').replace('.', '').length >= MAX_DIGITS) return current;
      return current === '0' ? digit : current + digit;
    });
    if (waitingForOperand || justEvaluated) {
      setWaitingForOperand(false);
      setJustEvaluated(false);
    }
  }, [waitingForOperand, justEvaluated]);

  const inputDecimal = useCallback(() => {
    if (display === 'Error' || waitingForOperand || justEvaluated) {
      setDisplay('0.');
      setWaitingForOperand(false);
      setJustEvaluated(false);
    } else if (!display.includes('.')) {
      setDisplay(`${display}.`);
    }
  }, [display, waitingForOperand, justEvaluated]);

  const calculate = (left, right, operation) => {
    switch (operation) {
      case '+': return left + right;
      case '-': return left - right;
      case '*': return left * right;
      case '/': return right === 0 ? Number.NaN : left / right;
      default: return right;
    }
  };

  const chooseOperator = useCallback((nextOperator) => {
    const inputValue = Number.parseFloat(display);
    if (operator && !waitingForOperand) {
      const result = calculate(storedValue, inputValue, operator);
      const formatted = formatResult(result);
      setDisplay(formatted);
      setStoredValue(formatted === 'Error' ? null : Number(formatted));
    } else {
      setStoredValue(inputValue);
    }
    setOperator(nextOperator);
    setWaitingForOperand(true);
    setJustEvaluated(false);
    setLastOperation(null);
  }, [display, operator, waitingForOperand, storedValue]);

  const equals = useCallback(() => {
    let left = storedValue;
    let right = Number.parseFloat(display);
    let activeOperator = operator;

    if (!activeOperator && lastOperation) {
      [activeOperator, right] = lastOperation;
      left = Number.parseFloat(display);
    }
    if (activeOperator == null || left == null) return;

    const result = formatResult(calculate(left, right, activeOperator));
    setDisplay(result);
    setStoredValue(null);
    setOperator(null);
    setWaitingForOperand(false);
    setJustEvaluated(true);
    setLastOperation([activeOperator, right]);
  }, [display, storedValue, operator, lastOperation]);

  const toggleSign = useCallback(() => {
    if (display === '0' || display === 'Error') return;
    setDisplay(display.startsWith('-') ? display.slice(1) : `-${display}`);
    setJustEvaluated(false);
  }, [display]);

  const percent = useCallback(() => {
    const value = Number.parseFloat(display) / 100;
    setDisplay(formatResult(value));
    setJustEvaluated(false);
  }, [display]);

  const backspace = useCallback(() => {
    if (display === 'Error' || waitingForOperand || justEvaluated) {
      setDisplay('0');
      setWaitingForOperand(false);
      setJustEvaluated(false);
      return;
    }
    const shortened = display.slice(0, -1);
    setDisplay(shortened === '' || shortened === '-' ? '0' : shortened);
  }, [display, waitingForOperand, justEvaluated]);

  const handleAction = useCallback((key) => {
    switch (key.action) {
      case 'digit': inputDigit(key.label); break;
      case 'decimal': inputDecimal(); break;
      case 'operator': chooseOperator(key.value); break;
      case 'equals': equals(); break;
      case 'clear': clear(); break;
      case 'sign': toggleSign(); break;
      case 'percent': percent(); break;
      case 'backspace': backspace(); break;
      default: break;
    }
  }, [inputDigit, inputDecimal, chooseOperator, equals, clear, toggleSign, percent, backspace]);

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const { key } = event;
      const match = KEYS.find((item) => item.action === 'digit' && item.label === key);
      if (match) {
        event.preventDefault();
        inputDigit(key);
      } else if (key === '.' || key === ',') {
        event.preventDefault(); inputDecimal();
      } else if (['+', '-', '*', '/'].includes(key)) {
        event.preventDefault(); chooseOperator(key);
      } else if (key === 'Enter' || key === '=') {
        event.preventDefault(); equals();
      } else if (key === 'Backspace') {
        event.preventDefault(); backspace();
      } else if (key === 'Escape' || key.toLowerCase() === 'c') {
        event.preventDefault(); clear();
      } else if (key === '%') {
        event.preventDefault(); percent();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [inputDigit, inputDecimal, chooseOperator, equals, backspace, clear, percent]);

  const expression = operator && storedValue !== null
    ? `${pretty(String(storedValue))} ${pretty(operator)}`
    : justEvaluated && lastOperation
      ? `${pretty(String(lastOperation[0]))} ${pretty(String(lastOperation[1]))} =`
      : 'READY';

  return (
    <main className="desktop">
      <div className="desktop-icons" aria-hidden="true">
        <div className="desktop-icon"><span className="icon-computer">▣</span><span>My Computer</span></div>
        <div className="desktop-icon"><span className="icon-bin">▤</span><span>Recycle Bin</span></div>
      </div>

      <section className="window" aria-label="Retro calculator">
        <header className="title-bar">
          <span className="title-icon" aria-hidden="true">▦</span>
          <span className="title-text">Calculator</span>
          <div className="window-controls" aria-hidden="true">
            <span className="window-control">_</span><span className="window-control">□</span><span className="window-control close">×</span>
          </div>
        </header>
        <div className="window-content">
          <nav className="menu-bar" aria-label="Calculator menu"><span><u>F</u>ile</span><span><u>E</u>dit</span><span><u>V</u>iew</span><span><u>H</u>elp</span></nav>
          <div className="expression" aria-live="polite">{expression}</div>
          <SegmentDisplay value={display} />
          <div className="keypad" aria-label="Calculator keypad">
            {KEYS.map((key) => (
              <button
                className={`key key-${key.kind} ${key.wide ? 'key-wide' : ''} ${key.action === 'operator' && operator === key.value ? 'key-selected' : ''}`}
                key={`${key.action}-${key.label}`}
                type="button"
                aria-label={key.aria ?? key.label}
                aria-pressed={key.action === 'operator' ? operator === key.value : undefined}
                onClick={() => handleAction(key)}
              >
                {key.label}
              </button>
            ))}
          </div>
          <footer className="status-bar"><span>Ready</span><span>Num Lock</span></footer>
        </div>
      </section>
      <div className="taskbar" aria-hidden="true">
        <div className="start-button"><span className="windows-mark">▦</span><b>Start</b></div>
        <div className="taskbar-divider" />
        <div className="taskbar-app"><span>▦</span> Calculator</div>
        <div className="tray"><span>◀</span> 12:00 PM</div>
      </div>
    </main>
  );
}
