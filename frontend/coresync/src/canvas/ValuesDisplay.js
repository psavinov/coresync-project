import React, { useState, useCallback, memo } from 'react';
import { useTranslation } from 'react-i18next';
import ValueCard from './ValueCard';
import Alert from 'react-bootstrap/Alert';
import { getRandomValueQuote } from '../util/constants/popularValueQuotes';
import ValueEditor from './ValueEditor';
import useStableRandom from '../util/useStableRandom';
import { clickable } from '../util/a11y';
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import Illustration from '../illustrations/Illustration';


const ValuesDisplay = memo(function ValuesDisplay({values, goals, selectedValue, setSelectedValue, addValue, updateValue, deleteValue, setOpenGoals}) {
    const { t } = useTranslation('canvas');
    const randomValueQuote = useStableRandom(getRandomValueQuote);
    const [openEditValue, setOpenEditValue] = useState(false);

    const handleOpenEditValue = useCallback(() => {
        setOpenEditValue(true);
    }, []);

    const handleCloseEditValue = useCallback(() => {
        setOpenEditValue(false);
    }, []);

    // Memoize the function that's passed to ValueCard to prevent re-renders
    const handleSetOpenGoals = useCallback((valueItem) => {
        return (flag) => {
            setSelectedValue(valueItem);
            setOpenGoals(flag);
        };
    }, [setSelectedValue, setOpenGoals]);

    return (
        <div className={styles.valuesContainer}>
            {values.length > 0 &&
                values.map((valueItem) => {
                    const goalsForValue = goals.filter(goal => goal.value_id === valueItem._id).length;
                    return (
                        <ValueCard
                            key={valueItem._id}
                            value={valueItem}
                            goalsCount={goalsForValue}
                            selectedValue={selectedValue}
                            setSelectedValue={setSelectedValue}
                            coordinates={valueItem.coordinates}
                            defaultValue={valueItem.defaultValue}
                            updateValue={updateValue}
                            deleteValue={deleteValue}
                            setOpenGoals={handleSetOpenGoals(valueItem)}
                        />
                    );
                }
            )}

            {!values.length && (
                <div className="d-flex flex-column align-items-center h-100">
                    <Illustration name="values" className="mt-auto mb-3" />
                    <Alert variant="warning" className="m-auto align-self-center">
                        <Icon name="alert" className="me-2" /> {t('value.empty')} <span className="alert-link btn-link" {...clickable(handleOpenEditValue)}>{t('value.empty_cta')}</span>
                    </Alert>

                    <figure className="text-center m-auto">
                        <blockquote className="blockquote">
                            <p>{randomValueQuote.quote}</p>
                        </blockquote>
                        <figcaption className="blockquote-footer">
                            {randomValueQuote.author}
                        </figcaption>
                    </figure>
                </div>
            )}

            {openEditValue && (
                <ValueEditor setOpen={handleCloseEditValue} addValue={addValue} updateValue={updateValue} currentValues={values} setSelectedValue={setSelectedValue}/>
            )}
        </div>
    );
});

export default ValuesDisplay;