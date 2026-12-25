'use client';

import Link from 'next/link';
import { sectionHref } from '../../../../config/workspaceSections';
import { EmptyState } from '../../../../components/ui/States';
import { Loading, Panel, useEsgData } from '../ui';
import { AtlasMap } from '../observatory/AtlasMap';
import { hectares } from '../observatory/texts';
import { Fact, FactList } from './parts';
import { useCarbonTexts } from './texts';

export default function PlacePart({ project: p, can }) {
  const { C, language } = useCarbonTexts();
  const id = p.project.content.site_id;
  const geo = useEsgData(id && !can.facilityOnly ? '/api/esg/geo/overview' : null);
  const site = geo.data?.sites.find((s) => s.site_id === id);
  const link = <Link href={sectionHref('observatory', id ? { site: id } : {})} className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline underline-offset-2">{C('place.toAtlas')}</Link>;
  const outline = site?.content.geometry;
  const name = site && ((language === 'bn' && site.content.name_bn) || site.title);
  return (
    <Panel title={C('place.title')} description={C('place.note')}>
      {p.project.content.hidden || (id && can.facilityOnly) ? <EmptyState title={C('place.hidden')}><span data-place-hidden>{C('place.hiddenNote')}</span></EmptyState>
        : !id ? <EmptyState title={C('place.none')} action={!can.facilityOnly && link}>{C('place.noneNote')}</EmptyState> : (
          <Loading state={geo}>{site && (
            <div className="space-y-4" data-place={id}>
              <FactList><Fact label={C('place.title')}>{name}</Fact><Fact label={C('place.area')}>{hectares(site.content.area_ha)} ha</Fact>
                {outline && <Fact label={C('place.points')} wide><span className="font-mono text-caption">{outline.coordinates.flat(outline.type === 'Polygon' ? 1 : 2).slice(0, -1).slice(0, 12).map(([lon, lat]) => `${lat.toFixed(4)}, ${lon.toFixed(4)}`).join(' · ')}</span></Fact>}</FactList>
              {outline ? <AtlasMap geometry={outline} name={name} canAsk={geo.data.live} readable={false} /> : <p className="text-ui text-fg-secondary">{C('place.protectedSite', { lat: site.content.centre[1], lon: site.content.centre[0] })}</p>}
              {link}
            </div>)}</Loading>)}
    </Panel>);
}
