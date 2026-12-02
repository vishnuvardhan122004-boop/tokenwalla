/** ROADMAP 102: web sign-up refused "K. Ramesh" and Telugu names as "letters only". */
import { NAME_RE } from './personName';

test.each(['K. Ramesh', 'B.Sai Kumar', 'లక్ష్మి', 'रमेश कुमार', "D'Souza", 'Ravi'])('accepts %s', (name) => {
  expect(NAME_RE.test(name)).toBe(true);
});

test.each(['R', '9876543210', '. Ramesh', 'Ravi123', ''])('refuses %p', (name) => {
  expect(NAME_RE.test(name)).toBe(false);
});
