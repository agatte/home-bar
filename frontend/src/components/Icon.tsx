const paths = {
  glass: 'M3 4H21L12 14Z M12 14V21 M7 21H17 M6 8H18 M14 9L20 1',
  book: 'M12 6Q7 3 2 5V19Q7 17 12 20Q17 17 22 19V5Q17 3 12 6V20 M12 6V20',
  bell: 'M2 18H22 M4 15A8 8 0 1 1 20 15Z M12 7V4 M10 4H14',
  bottle: 'M10 2H14V9L17 12V22H7V12L10 9Z M8 14H16 M8 19H16',
  settings: 'M3 7H8 M12 7H21 M3 17H13 M17 17H21 M8 7a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M13 17a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
  mix: 'M3 6H6Q8 6 10 10L13 15Q15 18 18 18H21M18 15L21 18 18 21 M3 18H6Q8 18 10 14 M13 9Q15 6 18 6H21 M18 3L21 6 18 9',
  search: 'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10 M15 15L21 21',
};
export default function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" className="bar-icon" viewBox="0 0 24 24"><path d={paths[name]} /></svg>;
}
