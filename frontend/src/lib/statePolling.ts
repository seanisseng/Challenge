/** A revision is usable only after its response was accepted by the screen. */
export function stateTag(value:unknown):string|undefined {
 return value&&typeof value==='object'&&'_etag' in value&&typeof value._etag==='string'?value._etag:undefined;
}
export function syncDelay(live:boolean,random=Math.random):number {
 return Math.round((live?60_000:5_000)*(.9+random()*.2));
}
