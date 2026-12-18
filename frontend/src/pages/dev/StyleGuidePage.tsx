// Development-only reference for the design system. Not routed in production builds.
import { useState, type ReactNode } from 'react';

import BudgetMeter from '../../components/common/BudgetMeter';
import { Button, ButtonLink } from '../../components/common/Button';
import Field from '../../components/common/Field';
import PageHeader from '../../components/common/PageHeader';
import PlateMark from '../../components/common/PlateMark';
import { EstimateNote, Price } from '../../components/common/Price';
import { EmptyState, ErrorState, LoadingState } from '../../components/common/StateMessage';
import Tag from '../../components/common/Tag';

const swatches = [
  ['primary #36523B', 'bg-primary'],
  ['secondary #6B705D', 'bg-secondary'],
  ['surface #FAF6ED', 'bg-surface'],
  ['text-main #252C24', 'bg-text-main'],
  ['accent #A64B32', 'bg-accent'],
  ['card #FFFFFF', 'bg-card'],
  ['primary-soft', 'bg-primary-soft'],
  ['accent-soft', 'bg-accent-soft'],
  ['surface-sunken', 'bg-surface-sunken'],
  ['danger', 'bg-danger'],
] as const;

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-16">
      <h2 className="text-3xl">{title}</h2>
      <hr className="rule mt-4 mb-8" />
      {children}
    </section>
  );
}

export default function StyleGuidePage() {
  const [budget, setBudget] = useState('');
  const budgetError =
    budget !== '' && Number(budget) <= 0 ? 'Enter a budget above ₺0.' : '';

  return (
    <div className="workspace">
      <PageHeader
        eyebrow="Development only"
        title="Design system"
        description="Tokens and shared components used across SofraPlan screens."
        actions={<ButtonLink to="/" variant="secondary">Back to home</ButtonLink>}
      />

      <Section title="Colour">
        <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {swatches.map(([name, bg]) => (
            <li key={name}>
              <div className={`h-20 rounded-lg ring-1 ring-border ${bg}`} />
              <p className="mt-2 text-sm font-medium">{name}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Type">
        <p className="eyebrow">An italic lead-in</p>
        <p className="mt-2 font-display text-6xl leading-[1.05] text-primary">Mercimek çorbası</p>
        <h2 className="mt-6 text-4xl">Heading two, Brygada 1918</h2>
        <h3 className="mt-4 text-2xl">Heading three for cards and sections</h3>
        <p className="mt-4 max-w-prose text-lg leading-relaxed text-secondary">
          Body text is set in Commissioner. Turkish characters such as ç, ğ, ı, İ, ö, ş and
          ü render in both families.
        </p>
      </Section>

      <Section title="Buttons">
        <div className="flex flex-wrap items-center gap-4">
          <Button>Generate plan</Button>
          <Button variant="secondary">Swap meal</Button>
          <Button variant="quiet">Clear pantry</Button>
          <Button size="sm">Small</Button>
          <Button disabled>Disabled</Button>
        </div>
      </Section>

      <Section title="Form fields">
        <div className="grid max-w-xl gap-6">
          <Field
            id="sg-budget"
            label="Weekly budget"
            hint="In Turkish lira. Type 0 to see the error state."
            error={budgetError}
          >
            {(control) => (
              <input
                {...control}
                className="input"
                type="number"
                step="0.01"
                inputMode="decimal"
                placeholder="1500"
                value={budget}
                onChange={(event) => setBudget(event.target.value)}
              />
            )}
          </Field>
          <Field id="sg-diet" label="Dietary preference">
            {(control) => (
              <select {...control} className="input" defaultValue="none">
                <option value="none">No preference</option>
                <option value="vegetarian">Vegetarian</option>
              </select>
            )}
          </Field>
        </div>
      </Section>

      <Section title="Tags and prices">
        <div className="flex flex-wrap items-center gap-3">
          <Tag>Vegetarian</Tag>
          <Tag tone="accent">Vegan</Tag>
          <Tag tone="neutral">Serves 4</Tag>
        </div>
        <div className="mt-6 flex flex-wrap items-baseline gap-8">
          <Price amount="42.50" />
          <Price amount="1500.00" emphasis />
        </div>
        <EstimateNote className="mt-3" />
      </Section>

      <Section title="Budget meter">
        <div className="grid gap-6 md:grid-cols-2">
          <BudgetMeter budget="1500.00" estimatedTotal="1180.00" remainingBudget="320.00" overBudget={false} />
          <BudgetMeter budget="1500.00" estimatedTotal="1725.50" remainingBudget="-225.50" overBudget />
        </div>
      </Section>

      <Section title="States">
        <div className="grid gap-6">
          <LoadingState label="Loading recipes…" />
          <EmptyState
            title="Your pantry is empty"
            description="Add what you already have at home, and it will be taken off your grocery list."
            action={<Button>Add an ingredient</Button>}
          />
          <ErrorState
            message="The recipe list couldn’t be reached. Check that the server is running, then try again."
            onRetry={() => undefined}
          />
        </div>
      </Section>

      <Section title="Plate mark">
        <div className="flex items-center gap-6">
          <PlateMark className="size-16" />
          <PlateMark variant="empty" className="size-16" />
        </div>
      </Section>
    </div>
  );
}
