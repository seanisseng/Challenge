import type {MapPoint} from './gameMap';

export function destinationRevealKey(sessionId:string,teamId:string,resetVersion:number,
 map?:{destination_revealed_at?:string|null;revealed_destination?:MapPoint|null}):string|null {
 if(!map?.destination_revealed_at||!map.revealed_destination)return null;
 return `challenge.destination-reveal:${sessionId}:${teamId}:${resetVersion}:${map.destination_revealed_at}`;
}
