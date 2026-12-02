-- Canonical player-facing catalog: clues/clues.md, revised 2026-12-02.
-- Preserve existing clue IDs, team unlocks and challenge bindings.
lock table public.game_sessions, public.clues, public.challenges, public.team_clues
    in access exclusive mode;
create temporary table clue_catalog_refresh (
    tier public.clue_tier not null, sort_order integer not null,
    title text not null, body text not null, primary key(tier,sort_order)
) on commit drop;
insert into clue_catalog_refresh values
    ('tier1',0,'Yellow Yellow, there she goes!','Yellow.'),
    ('tier1',1,'A familiar sound of man''s best friend','Woof Woof.'),
    ('tier1',2,'Net, net, what did we get?','Net.'),
    ('tier1',3,'A little letter, a little number, a little trouble!','C.'),
    ('tier1',4,'Green, green, what could it mean?','Green.'),
    ('tier1',5,'Someone''s singing, but who''s listening?','Siren.'),
    ('tier1',6,'A little grit in the mystery!','Sand.'),
    ('tier1',7,'Where the View Runs Out','Horizon.'),
    ('tier1',8,'A Cutting Remark','Blades'),
    ('tier1',9,'An Old Habit','Check Left Right Left'),
    ('tier1',10,'Just a Pair of Digits','26'),
    ('tier1',11,'The Taste of Somewhere','Salt.'),
    ('tier1',12,'Something Stuck in Time','Resin.'),
    ('tier1',13,'An Early Appearance','Dawn.'),
    ('tier1',14,'Double Trouble','Two tails.'),
    ('tier1',15,'A Softer Landing','Lawn.'),
    ('tier2',0,'The Morning Tenant','Borrow the sunrise''s address. Leave the sunset to somebody else.'),
    ('tier2',1,'An Unwritten Letter','The wind has licked an envelope with salt. The reply stays on this island.'),
    ('tier2',2,'Old Sunshine','Yesterday''s light has left its colour behind. Keep the shade; it has forgotten what wore it.'),
    ('tier2',3,'A Silent Conversation','One neighbour speaks to travellers who never set foot on these paths. Look nearby, not beneath it.'),
    ('tier2',4,'An Argument in the Air','An argument is stretched tight between two sides. Its punctuation travels through air; the floor remembers the shore.'),
    ('tier2',5,'A Song with No Sound','Two tails wait inside a circle. Nobody here has come to hear the song.'),
    ('tier2',6,'A Place to Stop','Some arrivals finish their journey before their passengers do. What rests here has no feet, and what leaves it does.'),
    ('tier2',7,'The Name''s Last Breath','The name ends where blue and yellow stop being separate. Find the beginning elsewhere.'),
    ('tier2',8,'Guests with Collars','The guests arrive wearing collars, but nobody has laid a table. Their introductions are made nose first.'),
    ('tier2',9,'Knives on Holiday','These blades have forgotten kitchens and ice. They carry their owners along a ribbon beside the salt.'),
    ('tier2',10,'A Rehearsal for Elsewhere','Small streets teach a large lesson. Before the journey begins, the eyes must perform their little dance.'),
    ('tier2',11,'A Thread Beneath the Map','A brown thread joins an old surname to a salty edge. It can bring you closer, but its underground rooms are not the answer.'),
    ('tier2',12,'The Sea''s Former Room','The sea once had the floor here. Someone changed the arrangement, and now shoes stand where water used to be.'),
    ('tier2',13,'An Unequal Neighbourhood','On one side, the ground keeps its shape. On the other, the view cannot hold still.'),
    ('tier2',14,'A Room Without a Roof','The floor is living, the ceiling is borrowed, and the guests bring their own places to sit.'),
    ('tier2',15,'A Shared Pace','Fast feet, slow feet, small wheels, tall wheels: nobody owns the whole ribbon.'),
    ('tier3',0,'Two Words, One Tower','Solve two words: fossilised tree resin; a light that guides ships. Put them together and search for the tower with that name in Singapore. The finish is nearby, not at the tower.'),
    ('tier3',1,'Build the Park','Solve these three words in order: opposite of WEST; where the sea meets the land; a public recreation space. Read them as one place name. That is the park containing the finish. Now mix blue and yellow: the resulting colour is the final word of your destination''s name.'),
    ('tier3',2,'Park the Answer','Use A=1, B=2, C=3. Decode 3, then place the digit 1 after it. In the coastal park, this is your carpark reference. Search its surrounding recreation area, not the parking bays.'),
    ('tier3',3,'Name the Game','Unscramble BEACH + L L V O E Y B A L L. Find the court for that sport near the finish. The court and a coffee outlet with a two-tailed logo are both nearby.'),
    ('tier3',4,'Read the Starts','Take the first letter of each word: Sailors Trade Amber Rings Before Unusual Coastal Kings Sing. Search the resulting coffee brand in the coastal park; the finish is near that outlet.'),
    ('tier3',5,'Three Steps Back','SDUNODQG JUHHQ. Every letter has moved three places forward in the alphabet. Move each one three places back, keeping the space. The answer is the destination''s name.'),
    ('tier3',6,'Five Answers, One Stop','Calculate separately: 3 squared; 1+1; 6 divided by 3; 10 divided by 2; 4 minus 3. Join the five answers in order. Look up that Singapore bus-stop code: its name identifies the area opposite the finish. Service 401 serves that stop; you do not need to board a bus.'),
    ('tier3',7,'An Address in Pieces','Nine hundred plus twenty gives the street number. Take the initials of East Coast Parkway for the road. Search the number and initials together in Singapore: the finish is in that recreation and dining area.');

-- Refuse to silently delete or overwrite extra custom catalog slots.
do $$
begin
    if exists (
        select 1 from public.clues c where not exists (
            select 1 from clue_catalog_refresh source
            where source.tier=c.tier and source.sort_order=c.sort_order
        )
    ) then
        raise exception 'Extra clue slots exist. Review them before refreshing the catalog.';
    end if;
end $$;

insert into public.clues(tier,sort_order,title,body,media_url)
select tier,sort_order,title,body,null from clue_catalog_refresh
on conflict(tier,sort_order) do update set
    title=excluded.title, body=excluded.body, media_url=excluded.media_url;
