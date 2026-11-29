import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';

const tokenPattern = /\{[a-zA-Z][a-zA-Z0-9_]*\}/g;

function signatures(text) {
  if (typeof text !== 'string' || !text.trim() || /[{}]/.test(text.replace(tokenPattern, ''))) {
    throw new TypeError('expected a complete non-empty message with simple named slots');
  }
  return (text.match(tokenPattern) || []).sort().join(' ');
}

function isSigned(source, variant, locale) {
  const proof = variant.signoff;
  return proof?.state === 'reviewed' && proof.locale === locale &&
    typeof proof.by === 'string' && Boolean(proof.by.trim()) &&
    proof.sourceHash === createHash('sha256').update(source).digest('hex') &&
    proof.hash === createHash('sha256').update(variant.text).digest('hex');
}

function inspect(data, release) {
  if (!Array.isArray(data.messages) || !data.messages.length ||
      !Array.isArray(data.locales) || !data.locales.length) {
    throw new TypeError('expected source messages and requested locales');
  }
  const findings = [];
  const pseudo = {};
  const keys = new Set();
  for (const message of data.messages) {
    if (typeof message.key !== 'string' || !message.key || keys.has(message.key)) {
      throw new TypeError('message keys must be unique and non-empty');
    }
    keys.add(message.key);
    const expectedSlots = signatures(message.source);
    const stretches = message.source.split(/(\{[a-zA-Z][a-zA-Z0-9_]*\})/);
    pseudo[message.key] = '⟦' + stretches.map((span, index) => index % 2 ? span :
      span.replace(/[aeiouAEIOU]/g, char => char + '\u0308' + char)).join('') + '⟧';
    for (const locale of data.locales) {
      const context = message.key + ' ' + locale;
      const entries = message.drafts?.[locale] || {};
      const matched = Intl.PluralRules.supportedLocalesOf(locale, {localeMatcher: 'lookup'});
      if (message.count && !matched.length) {
        findings.push(context + ': locale plural rules unavailable');
        continue;
      }
      const needed = message.count ?
        new Intl.PluralRules(matched[0]).resolvedOptions().pluralCategories : ['text'];
      if (message.count === 'explicit-zero') needed.push('=0');
      const actual = Object.keys(entries).sort().join(',');
      if (actual !== needed.sort().join(',')) findings.push(context + ': branch mismatch');
      for (const branch of needed) {
        if (!Object.hasOwn(entries, branch)) continue;
        const variant = entries[branch];
        if (!variant || typeof variant !== "object") {
          findings.push(context + "/" + branch + ": complete variant required");
          continue;
        }
        let validSignature = false;
        try {
          validSignature = signatures(variant.text) === expectedSlots;
        } catch (error) {
          if (!(error instanceof TypeError)) throw error;
        }
        if (!validSignature) findings.push(context + '/' + branch + ': named slots changed');
        if (release && (!validSignature || !isSigned(message.source, variant, locale))) {
          findings.push(context + '/' + branch + ': NOT ASSESSED: native review');
        }
      }
    }
  }
  return {findings, pseudo};
}

try {
  const [filename, flag] = process.argv.slice(2);
  if (!filename || (flag && flag !== '--release') || process.argv.length > 4) {
    throw new TypeError('expected FIXTURE [--release]');
  }
  const data = JSON.parse(readFileSync(filename, 'utf8'));
  const result = inspect(data, flag === '--release');
  console.log(JSON.stringify(result, null, 2));
  process.exitCode = Number(result.findings.length > 0);
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
