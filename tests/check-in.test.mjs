import test from 'node:test';
import assert from 'node:assert/strict';
import {clock} from '../web/check-in.mjs';

test('check-in, crossing and midnight labels use the entered terminal clock', () => {
  assert.equal(clock('15:00', -40), '14:20');
  assert.equal(clock('15:00', -30), '14:30');
  assert.equal(clock('15:00', 75), '16:15');
  assert.equal(clock('00:15', -40), '23:35 previous day');
  assert.equal(clock('23:30', 75), '00:45 next day');
  assert.equal(clock('', 75), '');
  assert.equal(clock('24:10', -40), '');
});
